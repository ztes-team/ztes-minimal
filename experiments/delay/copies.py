"""A record kept only in copies: every worker applies Axiom 0 on a copy of its own (DESIGN.md §3).

A copy is an ordinary ZTES record in a store of its own. Its worker is the unchanged Z₀ with one
abstraction. No store is shared and no insert is conditional between workers. An event leaves its
copy as a message: address (lineage, position in the lineage), payload, the versions it names and
its reads, that is, how many events of each stream it needs. Another copy records it by Rec at its
own next free position once it holds the reads.
"""
import random
from collections import namedtuple

from ztes.model import types
from ztes.service import AbstractionService
from ztes.substrate import events, lookups
from ztes.substrate.governance import carried
from ztes.substrate.store import MemoryStore, read, tip, wrote
from ztes.substrate.z0 import ADMITTED, Z0
from ztes.system import sources
from ztes.system.system import System

Message = namedtuple("Message", "payload ontology criterion carries reads")
quiet = lambda *_: None


def content(m):
    """What a write puts at an address: the payload, the versions and carried specifications. The reads are evidence, not part of the record."""
    return types.canon([m.payload, m.ontology, m.criterion, m.carries])


class Copy:
    """One worker and its copy of the record."""

    def __init__(self, name, initial, source=None, determinate=False):
        """name: the abstraction this worker invokes; initial: the events every copy starts from."""
        self.name, self.initial, self.source, self.determinate = name, initial, source, determinate
        self.reset()

    def reset(self):
        """The initial record only: the state at the start and after a crash."""
        self.store = MemoryStore()
        for n, e in enumerate(self.initial):
            self.store.put_if_absent(n, e)
        read(self.store)
        self.z0 = Z0(self.store, {self.name: AbstractionService(self.store, self.name)})
        self.have, self.sent, self.log, self.due = {}, {}, [], True

    def count(self, lineage):
        return self.have.get(lineage, 0)

    def _reads(self, C):
        """How many events of each stream a judgment on C needs: the declared streams, the own stream and
        the events that carried the versions in force."""
        out = {a: self.count(a) for a in {self.name, *lookups.horizon(C, self.name)} if self.count(a)}
        for role in ("ontology", "criterion"):
            n = C.index.spec_at[lookups.active(C, self.name, role)][0]
            c = C[n]["coord"]
            if c["kind"] == "exec":
                a = c["abstraction"]
                out[a] = max(out.get(a, 0), C.index.count([a], n + 1))
        return out

    def _keep(self, lineage, m):
        self.have[lineage] = j = self.count(lineage) + 1
        self.sent[lineage, j] = m
        self.log.append((lineage, j))
        return j

    def attempt(self):
        """One invocation of Axiom 0 on this copy. Returns the address and the message of an admitted event."""
        occurrence = self.source.next() if self.source else None
        result, w = self.z0.execute(self.name, occurrence)
        self.due = result == ADMITTED                        # its own event: evaluate again
        if result != ADMITTED:
            return None
        n = self.z0.position
        C = read(self.store)
        c = C[n]["coord"]
        m = Message(C[n]["payload"], c["ontology"], c["criterion"], c.get("carries"), self._reads(C[:n]))
        return (self.name, self._keep(self.name, m)), m

    def ready(self, m):
        """Does this copy hold the reads of m?"""
        return all(self.count(a) >= r for a, r in m.reads.items())

    def receive(self, lineage, m):
        """Record the next event of `lineage` at the next free position of this copy."""
        C = read(self.store)
        e = events.exec_event(C, lineage, m.ontology, m.criterion, m.payload, tip(self.store, C), m.carries)
        assert self.store.put_if_absent(len(C), e)
        wrote(self.store, len(C), e)
        self._keep(lineage, m)
        if lineage in {self.name, *lookups.horizon(C, self.name)} or any(d["abstraction"] == self.name for d in carried(e)):
            self.due = True                                  # its horizon, or a specification of its own

    def record(self):
        return [dict(e) for e in read(self.store)]


class Copies:
    """A system executed over copies. single: the lineages with one writer; the others may have several."""

    def __init__(self, system, single=(), workers=1):
        self.system = System(system) if not isinstance(system, System) else system
        st = MemoryStore()
        self.system.run(st, log=quiet, plan=[{"phase": 1}, {"phase": 2}])
        self.initial = [dict(e) for e in read(st)]
        src = sources.make(self.system.declared_sources)
        self.single, self.workers = set(single) | set(src), workers
        self.copies, self.written = [], {}
        for a in self.system.abstractions:
            self._start(a, src.get(a))

    def _start(self, a, source=None):
        one = a in self.single
        self.copies += [Copy(a, self.initial, source, not one) for _ in range(1 if one else self.workers)]

    def attempt(self, w):
        """One attempt of the worker of copy w; an abstraction born by its event gets workers of its own."""
        got = w.attempt()
        if got:
            address, m = got
            self.written.setdefault(address, set()).add(content(m))
            for d in (m.carries or {"specs": []})["specs"]:
                if d["abstraction"] not in {c.name for c in self.copies}:
                    self._start(d["abstraction"])
        return got

    # ---- the transfers possible now, kept up to date step by step ----

    def _refresh(self, w, lineages):
        """The entries (copy, lineage) of copy number w: from which copies it can take the next event."""
        c = self.copies[w]
        for a in lineages:
            k = c.count(a) + 1
            froms = [u for u in self.holders.get((a, k), ()) if c.ready(self.copies[u].sent[a, k])]
            if froms:
                self.moves[w, a] = froms
            else:
                self.moves.pop((w, a), None)

    def _all(self):
        """Compute every entry again: at the start, and when a copy was emptied or came into being."""
        self.holders, self.moves = {}, {}
        for u, c in enumerate(self.copies):
            for address in c.log:
                self.holders.setdefault(address, []).append(u)
        for w in range(len(self.copies)):
            self._refresh(w, self._lineages())

    def _lineages(self):
        return sorted({a for a, _ in self.holders})

    def _changed(self, w, address, n):
        """Copy w has just recorded `address`; n: the number of copies before the step."""
        if len(self.copies) != n:
            return self._all()
        self.holders.setdefault(address, []).append(w)
        self._refresh(w, self._lineages())
        for u in range(n):
            if u != w and self.copies[u].count(address[0]) + 1 == address[1]:
                self._refresh(u, (address[0],))

    def step(self, w, lineage=None, source=None):
        """An attempt of copy w, or with `lineage` the transfer of its next event from copy `source`."""
        n, c = len(self.copies), self.copies[w]
        if lineage is None:
            got = self.attempt(c)
            if got:
                self._changed(w, got[0], n)
            return got
        address = lineage, c.count(lineage) + 1
        c.receive(lineage, self.copies[source].sent[address])
        self._changed(w, address, n)

    def run(self, seed, crashes=0, limit=200_000):
        """Steps drawn from `seed` until no step can change a copy. Returns the counts of the run."""
        rnd = random.Random(seed)
        lag = rnd.choice((0.05, 0.3, 1, 3))
        n = {"attempts": 0, "transfers": 0, "not admitted": 0, "crashes": 0, "lag": lag}
        self._all()
        while True:
            due = [w for w, c in enumerate(self.copies) if c.due]
            if not due and not self.moves:
                return n
            assert n["attempts"] + n["transfers"] < limit, "the run does not end"
            if n["crashes"] < crashes and rnd.random() < 0.02:
                self.copies[rnd.choice([w for w, c in enumerate(self.copies) if c.determinate])].reset()
                self._all()
                n["crashes"] += 1
            elif rnd.random() * (len(due) + lag * len(self.moves)) < len(due):
                n["attempts"] += 1
                n["not admitted"] += self.step(rnd.choice(due)) is None
            else:
                w, a = rnd.choice(sorted(self.moves))
                self.step(w, a, rnd.choice(self.moves[w, a]))
                n["transfers"] += 1


def streams(C):
    """lineage → its payloads, without the profile that a plan may add."""
    out = {}
    for e in C:
        c = e["coord"]
        if c["kind"] == "exec" and c["abstraction"] != "profile":
            out.setdefault(c["abstraction"], []).append(types.canon(e["payload"]))
    return out
