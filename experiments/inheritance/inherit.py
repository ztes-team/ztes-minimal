"""Inheritance across a new beginning: read sets, witness sets and gapped replay of an inherited record.

A successor that keeps only part of a record C can still verify an admission t if what it keeps
contains a witness set of t: t itself and, closed downwards, every event that the checks of an event
of the set read (DESIGN.md, §1). This module computes those sets and verifies inherited records.

    reads(n)          the mandatory reads of event n and its existence reads (select "exists")
    witness(t)        the least closure of {t}, with the latest candidate for each existence read
    Verifier          gapped replay of what an inheritance gives a verifier:
                        skeleton   the coordinates of every event (they carry the hash links) and the
                                   payloads of S; a read that the coordinates show and S lacks is a
                                   rejection
                        naive      the events of S only; it follows the reads it can see
                        recompute  with the skeleton, the payload of an internal (non-boundary)
                                   execution event is computed again and authenticated by the link
                                   that the next coordinate (or the head) records

Gapped replay applies every check of substrate/replay.py except the two that compare an event with
an omitted one: its position in the shared order and its hash link. Bindings, version lookups and
judgments are evaluated on the events present before the event, at their positions.

Read sets are conservative for the selects that need a value or a count over a lineage: "all",
"count", "one", "map" and every filtered or windowed binding read every event of the lineages
before n. Only "last" and "first" without a filter read one event, and "exists" one candidate. A
conservative read set still gives a witness set; it can only be larger than the least one.
"""
from ztes.model import judge, realize, types
from ztes.model.view import Index, Record
from ztes.substrate import events as zevents
from ztes.substrate import lookups
from ztes.substrate.governance import carry, refusal

ERRORS = (AssertionError, KeyError, TypeError, ValueError, IndexError, AttributeError)
KPI = "profile"


class Fail(Exception):
    pass


# ---- the reads of one event, from coordinates and specification payloads ----

class Layout:
    """Positions by lineage, from the coordinates a verifier knows of."""

    def __init__(self, coords):
        self.coords = coords
        self.exec_pos, self.adm, self.versions = {}, {}, {}
        for n in sorted(coords):
            c = coords[n]
            if c["kind"] == "spec":
                self.adm[c["addr"]] = (n, None)
                self.versions.setdefault((c["abstraction"], c["role"]), []).append(n)
            elif c["kind"] == "exec":
                self.exec_pos.setdefault(c["abstraction"], []).append(n)
                for k, d in enumerate(c.get("carries", {}).get("specs", [])):
                    self.adm[d["addr"]] = (n, k)
                    self.versions.setdefault((d["abstraction"], d["role"]), []).append(n)

    def active(self, a, role, n):
        best = None
        for p in self.versions.get((a, role), ()):
            if p < n:
                best = p
        return best

    def lineage(self, src, n):
        return sorted(p for a in src for p in self.exec_pos.get(a, ()) if p < n)

    def spec_reads(self, a, role, n, carried_before=()):
        """What τ_root reads to admit a specification of (a, role) at n: every earlier version of the
        lineage (it counts them) and, for an ontology, the active criterion it must be bound to."""
        mand = {p for p in self.versions.get((a, role), ()) if p < n}
        if role == "ontology" and a not in carried_before:
            p = self.active(a, "criterion", n)
            if p is not None:
                mand.add(p)
        return mand

    def reads(self, n, spec_payload):
        """(mandatory reads, existence reads) of event n; spec_payload(addr) gives a specification."""
        c = self.coords[n]
        if c["kind"] == "genesis":
            return set(), []
        if c["kind"] == "spec":
            return self.spec_reads(c["abstraction"], c["role"], n), []
        mand, alts = {self.adm[c["ontology"]][0], self.adm[c["criterion"]][0]}, []
        for addr in (c["ontology"], c["criterion"]):
            s = spec_payload(addr)
            for lineage in s.get("requires", {}):
                mand |= set(self.lineage([lineage], n))
            for b in s["inputs"]["context"].values():
                src = [b["from"]] if isinstance(b["from"], str) else list(b["from"])
                P = self.lineage(src, n)
                plain = not any(k in b for k in ("where", "window", "frozen"))
                sel = b["select"]
                if sel == "last" and plain:
                    mand |= set(P[-1:])
                elif sel == "first" and plain:
                    mand |= set(P[:1])
                elif sel == "exists" and plain:
                    if P:
                        alts.append(tuple(P))
                else:
                    mand |= set(P)
        crit = set()
        for d in c.get("carries", {}).get("specs", []):
            mand |= self.spec_reads(d["abstraction"], d["role"], n, crit)
            if d["role"] == "criterion":
                crit.add(d["abstraction"])
        mand.discard(n)
        return mand, alts


def spec_from(K):
    """spec_payload for a whole record K."""
    lay = Layout({n: e["coord"] for n, e in enumerate(K)})

    def get(addr):
        pos, k = lay.adm[addr]
        e = K[pos]
        return e["payload"] if k is None else e["payload"][e["coord"]["carries"]["field"]][k]
    return lay, get


def witness(K, t, lay_get=None):
    """The least set of positions that contains t and is closed under reads, taking for each existence
    read the latest candidate unless one is already in the set."""
    lay, get = lay_get or spec_from(K)
    W, stack = set(), [t]
    while stack:
        k = stack.pop()
        if k in W:
            continue
        W.add(k)
        mand, alts = lay.reads(k, get)
        stack += [r for r in mand if r not in W]
        for A in alts:
            if not any(x in W for x in A):
                stack.append(A[-1])
    return sorted(W)


def kinds(K):
    """Position -> 'genesis', 'spec', 'boundary' or 'internal'."""
    lay, get = spec_from(K)
    out = {}
    for n, e in enumerate(K):
        c = e["coord"]
        if c["kind"] == "exec":
            out[n] = "boundary" if get(c["ontology"]).get("boundary") else "internal"
        else:
            out[n] = c["kind"]
    return out


def governing(K):
    """Positions of governing events: a specification version after the first, or an execution
    event that carries specifications (a new regime begins with it)."""
    return [n for n, e in enumerate(K)
            if (e["coord"]["kind"] == "spec" and e["payload"]["version"] > 1) or "carries" in e["coord"]]


def final_result(K):
    """The last execution event of an abstraction other than the KPI profile."""
    for n in range(len(K) - 1, -1, -1):
        c = K[n]["coord"]
        if c["kind"] == "exec" and c["abstraction"] != KPI:
            return n
    return None


# ---- gapped replay ----

def check_event(R, e):
    """The checks of replay.check except the position and the hash link."""
    c, payload = e["coord"], e["payload"]
    if c["kind"] == "genesis":
        if e != zevents.genesis():
            raise AssertionError("genesis differs")
        return
    if c["kind"] == "spec":
        expected = zevents.spec_event(R, payload, prev=c["prev"])["coord"]
        if c["addr"] != expected["addr"] or types.canon(c) != types.canon(expected):
            raise AssertionError("S1.3 specification address")
        why = refusal(R, payload)
        if why is not None:
            raise AssertionError(f"S1.3 specification not admissible: {why}")
        return
    a = c["abstraction"]
    if c["ontology"] != lookups.active(R, a, "ontology"):
        raise AssertionError("S1.3 ontology version not active")
    if c["criterion"] != lookups.active(R, a, "criterion"):
        raise AssertionError("S1.3 criterion version not active")
    o = lookups.load(R, c["ontology"])
    if o.get("boundary"):
        w = realize(R, o, types.decode(o["returns"], payload))
        if types.canon(w) != types.canon(payload):
            raise AssertionError("S1.4 boundary type")
    else:
        w = realize(R, o)
        if w is not None:
            w = carry(R, o, w)[0]
        if w is None or types.canon(w) != types.canon(payload):
            raise AssertionError("S1.2/S1.4 realization differs")
    if not judge(R, lookups.load(R, c["criterion"]), w):
        raise AssertionError("S1.2 criterion is false on replay")
    _, carries, why = carry(R, o, payload, bind=False)
    if why is not None:
        raise AssertionError("S1.3 carried specification refused")
    expected = zevents.exec_event(R, a, c["ontology"], c["criterion"], payload, c["prev"], carries)["coord"]
    if types.canon(c) != types.canon(expected):
        raise AssertionError("S1.3 coordinate")


class Verifier:
    """One verification of one target from one inheritance."""

    def __init__(self, coords, payloads, N, head=None, skeleton=True, recompute=False):
        self.lay, self.payloads, self.N = Layout(coords), payloads, N
        self.coords = coords
        self.head, self.skeleton, self.recompute = head, skeleton, recompute
        self.done, self.failed, self.recomputed = {}, set(), set()

    def record(self, n):
        evs, ix = [None] * self.N, Index()
        for k in sorted(self.done):
            if k < n:
                evs[k] = self.done[k]
                ix.add(k, self.done[k])
        return Record(evs, n, ix)

    def spec_payload(self, addr):
        if addr not in self.lay.adm:
            raise Fail("specification unknown")
        pos, k = self.lay.adm[addr]
        self.ensure(pos)
        e = self.done[pos]
        return e["payload"] if k is None else e["payload"][e["coord"]["carries"]["field"]][k]

    def link(self, n):
        return self.coords[n + 1]["prev"] if n + 1 < self.N else self.head

    def ensure(self, n):
        """Make event n available and verified, or raise Fail."""
        if n in self.done:
            return
        if n in self.failed:
            raise Fail("failed before")
        try:
            if n not in self.coords:
                raise Fail("event unknown")
            c = self.coords[n]
            if c["kind"] != "genesis":
                mand, alts = self.lay.reads(n, self.spec_payload)
                for r in sorted(mand):
                    self.ensure(r)
                for A in alts:
                    if any(x in self.done for x in A):
                        continue
                    for x in reversed(A):
                        try:
                            self.ensure(x)
                            break
                        except Fail:
                            continue
                    else:
                        raise Fail("no witness for an existence read")
            if n in self.payloads:
                e = {"coord": c, "payload": self.payloads[n]}
            elif self.recompute and c["kind"] == "exec" and not self.spec_payload(c["ontology"]).get("boundary"):
                R = self.record(n)
                o = self.spec_payload(c["ontology"])
                w = realize(R, o)
                if w is None:
                    raise Fail("recomputation undefined")
                e = {"coord": c, "payload": carry(R, o, w)[0]}
                self.recomputed.add(n)
            else:
                raise Fail("missing payload")
            if self.skeleton and zevents.addr(e) != self.link(n):
                raise Fail("hash link")
            if c["kind"] != "genesis":
                check_event(self.record(n), e)
            self.done[n] = e
        except Fail:
            self.failed.add(n)
            raise
        except ERRORS as x:
            self.failed.add(n)
            raise Fail(f"{type(x).__name__}: {x}")

    def verdict(self, t):
        try:
            self.ensure(t)
            return True
        except Fail:
            return False


def skeleton_verdict(K, S, t, recompute=False, payload_positions=None):
    P = S if payload_positions is None else payload_positions
    v = Verifier({n: e["coord"] for n, e in enumerate(K)}, {n: K[n]["payload"] for n in P}, len(K),
                 head=zevents.addr(K[-1]), skeleton=True, recompute=recompute)
    return v.verdict(t), v


def naive_verdict(K, S, t):
    v = Verifier({n: K[n]["coord"] for n in S}, {n: K[n]["payload"] for n in S}, len(K), skeleton=False)
    return v.verdict(t), v


def gapped_whole(K):
    """Gapped replay of every event of the whole record: the positions where it fails."""
    v = Verifier({n: e["coord"] for n, e in enumerate(K)}, {n: e["payload"] for n, e in enumerate(K)},
                 len(K), head=zevents.addr(K[-1]), skeleton=True)
    bad = []
    for n in range(len(K)):
        try:
            v.ensure(n)
        except Fail as x:
            bad.append((n, str(x)))
    return bad


def inherited_equal(K1, S1, K2, S2):
    """Do two inheritances give a naive verifier the same events at the same positions?"""
    return S1 == S2 and len(K1) == len(K2) and all(types.canon(K1[n]) == types.canon(K2[n]) for n in S1)
