"""Judgments on copies: the replay on the reads, the relation → of Lemma 12, and every schedule (DESIGN.md)."""
import itertools
import random

from ztes.model import judge
from ztes.model.view import Index, Record
from ztes.substrate import events, lookups

from copies import Copy


# ---- one event judged on a chosen part of the streams ----

def record_of(initial, parts, order=None):
    """A record of the initial events and, after them, the events of the given parts [(lineage, [message, …]), …].

    The streams are joined one after the other or, with `order` (a random generator), interleaved at
    random; the events of one stream keep their order. The hash links are not computed: no judgment reads them.
    """
    C, ix = [], Index()
    for e in initial:
        ix.add(len(C), e)
        C.append(e)
    queue = [(a, m) for a, ms in parts for m in ms]
    if order is not None:
        names = [a for a, _ in queue]
        order.shuffle(names)
        rest = {a: iter(ms) for a, ms in parts}
        queue = [(a, next(rest[a])) for a in names]
    for a, m in queue:
        e = {"coord": {"n": len(C), "kind": "exec", "abstraction": a, "ontology": m.ontology, "criterion": m.criterion,
                       **({"carries": m.carries} if m.carries else {}), "prev": events.GENESIS}, "payload": m.payload}
        ix.add(len(C), e)
        C.append(e)
    return Record(C, len(C), ix)


def holds(P, name, m):
    """Does the judgment of the event (name, m) hold on the record P: its versions in force, its criterion true?"""
    return (lookups.active(P, name, "ontology") == m.ontology and lookups.active(P, name, "criterion") == m.criterion
            and bool(judge(P, lookups.load(P, m.criterion), m.payload)))


def on_reads(initial, streams, address, order=None):
    """The replay on the reads: is the judgment of an event true on the record built from its reads alone?"""
    a, j = address
    m = streams[a][j - 1]
    assert m.reads.get(a, 0) == j - 1, "an event reads its own stream up to itself"
    return holds(record_of(initial, [(b, streams[b][:r]) for b, r in sorted(m.reads.items())], order), a, m)


# ---- a finite set of events ----

def linear(E, before):
    """Every order of E in which each event follows the events of before[e]."""
    def go(done, left):
        if not left:
            yield tuple(done)
        for e in left:
            if all(p in done for p in before[e]):
                yield from go(done + [e], [x for x in left if x != e])
    yield from go([], sorted(E))


def acyclic(E, edges):
    left = set(E)
    while left:
        free = {e for e in left if not any(b == e and a in left for a, b in edges)}
        if not free:
            return False
        left -= free
    return True


class Set:
    """The events of a final state of a small system, with their reads: Lemma 12 checked by its definition."""

    def __init__(self, initial, streams):
        self.initial, self.streams = initial, streams
        self.E = [(a, j) for a in sorted(streams) for j in range(1, len(streams[a]) + 1)]
        self.reads = {(a, j): {(b, i) for b, r in streams[a][j - 1].reads.items() for i in range(1, r + 1)} for a, j in self.E}
        assert all(self.reads[e] <= set(self.E) for e in self.E), "the set contains the reads of its members"
        self.memo = {}

    def judged(self, e, lengths):
        """The judgment of e on the copy with these lengths of the streams."""
        key = e, tuple(sorted((a, n) for a, n in lengths.items() if n))
        if key not in self.memo:
            self.memo[key] = holds(record_of(self.initial, [(a, self.streams[a][:n]) for a, n in key[1]]), e[0], self.streams[e[0]][e[1] - 1])
        return self.memo[key]

    def valid(self, order):
        """Check indices, applicable versions and acceptance. The search does not reconstruct Rec or run ω."""
        have = {}
        for a, j in order:
            if have.get(a, 0) != j - 1 or not self.judged((a, j), have):
                return False
            have[a] = j
        return True

    def relation(self):
        """The pairs of →: e′ is read by e, and e″ is an objection to e."""
        edges = {(p, e) for e in self.E for p in self.reads[e]}
        for e in self.E:
            low = {a: self.streams[e[0]][e[1] - 1].reads.get(a, 0) for a in self.streams}
            top = {a: e[1] - 1 if a == e[0] else len(self.streams[a]) for a in self.streams}
            copies = [dict(zip(low, n)) for n in itertools.product(*(range(low[a], top[a] + 1) for a in low))]
            for x in self.E:
                if x != e and x not in self.reads[e]:
                    around = [U for U in copies if U[x[0]] >= x[1]]
                    if around and not any(self.judged(e, U) for U in around):
                        edges.add((e, x))
        return edges

    def study(self):
        """Count read-respecting orders that pass the judgment checks and test the graph of Lemma 12."""
        orders = list(linear(self.E, self.reads))
        edges = self.relation()
        valid = [o for o in orders if self.valid(o)]
        after = {e: {a for a, b in edges if b == e} for e in self.E}
        ok = acyclic(self.E, edges)
        return {"events": len(self.E), "orders": len(orders), "valid": len(valid), "acyclic": ok,
                "valid are the linear extensions of →": set(valid) == (set(linear(self.E, after)) if ok else set())}


# ---- every schedule of a small system ----

def needs(initial, name):
    """The streams a worker of `name` must take: those its versions declare, and those that these need in turn."""
    ix = Index()
    for n, e in enumerate(initial):
        ix.add(n, e)
    C = Record(initial, len(initial), ix)
    seen, todo = set(), [name]
    while todo:
        a = todo.pop()
        if a not in seen:
            seen.add(a)
            todo += lookups.horizon(C, a)
            # an event of another stream that carries a specification of a is needed as well
            for b in {e["coord"]["abstraction"] for e in initial if e["coord"]["kind"] == "spec"}:
                o = lookups.load(C, lookups.active(C, b, "ontology"))
                if b != a and any(isinstance(v, list) and any(isinstance(s, dict) and s.get("abstraction") == a for s in v)
                                  for v in (o.get("constants") or {}).values()):
                    todo.append(b)
    return seen


class Explorer:
    """All sequences of steps. A state is, for each copy, the messages it holds of each stream.

    A judgment depends on a copy alone, so its outcome is computed once per state of a copy, by the worker of
    copies.py on a real record. An attempt that appends nothing changes no state and is not a step.
    """

    def __init__(self, k):
        """k: the Copies of a system without sources and without abstractions born in the run."""
        self.k, self.names = k, [c.name for c in k.copies]
        self.need = [needs(k.initial, a) for a in self.names]
        self.outcome, self.paths, self.store = {}, {}, {}

    def _attempt(self, name, copy):
        """The message that a worker of `name` adds on this copy, or None."""
        key = name, copy
        if key not in self.outcome:
            c = Copy(name, self.k.initial)
            left = {a: list(ms) for a, ms in copy}
            while any(left.values()):
                a = next(a for a in sorted(left) if left[a] and c.ready(self.store[left[a][0]]))
                c.receive(a, self.store[left[a].pop(0)])
            got = c.attempt()
            self.outcome[key] = self._name(got[1]) if got else None
        return self.outcome[key]

    def _name(self, m):
        """A message as a hashable name; the message itself is in self.store."""
        x = repr((m.payload, m.ontology, m.criterion, m.carries, sorted(m.reads.items())))
        self.store[x] = m
        return x

    def steps(self, state):
        """Every step possible in a state, as (label, next state)."""
        held = [dict(c) for c in state]
        out = []

        def put(w, a, x):
            d = dict(held[w])
            d[a] = d.get(a, ()) + (x,)
            return state[:w] + (tuple(sorted(d.items())),) + state[w + 1:]

        for w, name in enumerate(self.names):
            x = self._attempt(name, state[w])
            if x is not None:
                out.append((("admit", w, name), put(w, name, x)))
            for a in sorted(self.need[w]):
                k = len(held[w].get(a, ()))
                for x in sorted({h[a][k] for h in held if len(h.get(a, ())) > k}):
                    if all(len(held[w].get(b, ())) >= r for b, r in self.store[x].reads.items()):
                        out.append((("take", w, a, x), put(w, a, x)))
        return out

    def run(self):
        """{final state: number of sequences that end there}, and the number of states."""
        start = tuple(() for _ in self.names)
        order, seen, todo = [], {start}, [start]
        nexts = {}
        while todo:                                                   # all states, by the number of events held
            s = todo.pop()
            nexts[s] = [t for _, t in self.steps(s)]
            for t in nexts[s]:
                if t not in seen:
                    seen.add(t)
                    todo.append(t)
        size = lambda s: sum(len(ms) for c in s for _, ms in c)
        count = dict.fromkeys(seen, 0)
        count[start] = 1
        for s in sorted(seen, key=size):                              # a step adds one event to one copy
            for t in nexts[s]:
                count[t] += count[s]
        return {s: count[s] for s in seen if not nexts[s]}, len(seen)

    def contents(self, state):
        """address → the messages that the copies of a state hold there."""
        out = {}
        for c in state:
            for a, ms in c:
                for j, x in enumerate(ms, 1):
                    out.setdefault((a, j), set()).add(x)
        return out

    def streams(self, state):
        """The streams of a state in which no address has two contents (reads may differ between two writers)."""
        got, out = self.contents(state), {}
        for a, j in sorted(got):
            out.setdefault(a, []).append(self.store[min(got[a, j])])
        return out


# ---- Part A: Lemma 12 without ZTES ----

def abstract(n=4):
    """Every instance with n events in n streams: (reads, objections) by event; compare orders with →."""
    options = []
    for e in range(n):
        ways = []
        for states in itertools.product(*[("read", "object", "none") if x < e else ("object", "none") for x in range(n) if x != e]):
            others = [x for x in range(n) if x != e]
            ways.append((frozenset(x for x, s in zip(others, states) if s == "read"), frozenset(x for x, s in zip(others, states) if s == "object")))
        options.append(ways)
    perms = list(itertools.permutations(range(n)))
    place = {p: {e: i for i, e in enumerate(p)} for p in perms}
    out = {"instances": 0, "acyclic": 0, "disagreements": 0}
    for inst in itertools.product(*options):
        edges = {(x, e) for e in range(n) for x in inst[e][0]} | {(e, x) for e in range(n) for x in inst[e][1]}
        ext = {p for p in perms if all(place[p][a] < place[p][b] for a, b in edges)}
        good = set()
        for p in perms:                                               # each event judged on the events before it
            before = set()
            for e in p:
                if not inst[e][0] <= before or inst[e][1] & before:
                    break
                before.add(e)
            else:
                good.add(p)
        ok = acyclic(range(n), edges)
        out["instances"] += 1
        out["acyclic"] += ok
        out["disagreements"] += good != ext or ok != bool(good)
    return out


def joint(runs=2000, n=4, seed=32):
    """The control: a judgment also fails when both events of a given pair precede. → is computed by its definition."""
    rnd, found = random.Random(seed), 0
    for _ in range(runs):
        pairs = {e: frozenset(rnd.sample([x for x in range(n) if x != e], 2)) for e in range(n)}
        # no event alone makes a judgment fail on every copy, so → has no objection and no reads: it is acyclic
        found += not any(all(not pairs[e] <= set(p[:i]) for i, e in enumerate(p)) for p in itertools.permutations(range(n)))
    return {"runs": runs, "acyclic without a Valid order": found}
