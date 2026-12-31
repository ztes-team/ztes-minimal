"""Run study X33, replay from separate logs (DESIGN.md), and write its results.

    python experiments/separate-logs/run.py            # compute and write results/ (a few minutes)
    python experiments/separate-logs/run.py --check    # compute again and compare with results/
"""
import argparse
import bisect
import hashlib
import itertools
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT), str(HERE.parent / "inheritance")]

import corpus  # noqa: E402
from ztes.model import judge  # noqa: E402
from ztes.model.epistemic import lineages  # noqa: E402
from ztes.model.errors import SpecError  # noqa: E402
from ztes.model.view import Index, Record  # noqa: E402
from ztes.substrate.governance import carried  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.system.system import System  # noqa: E402

RESULTS = HERE / "results"
quiet = lambda *_: None


class Logs:
    """A record taken apart into its separate logs: the stream of every lineage and the versions of every criterion."""

    def __init__(self, K):
        self.K, self.streams, self.versions, self.specs = K, {}, {}, {}
        for n, e in enumerate(K):
            c = e["coord"]
            if c["kind"] == "exec":
                self.streams.setdefault(c["abstraction"], []).append(n)
                for d, s in zip(carried(e), e["payload"][c["carries"]["field"]] if "carries" in c else ()):
                    self._version(n, d, s)
            elif c["kind"] == "spec":
                self._version(n, c, e["payload"])

    def _version(self, n, d, s):
        self.specs[d["addr"]] = s
        if d["role"] == "criterion":
            self.versions.setdefault(d["abstraction"], []).append((n, d["addr"]))

    def cut(self, a, k):
        """How many events of the stream of a stand before position k."""
        return bisect.bisect_left(self.streams.get(a, ()), k)

    def criterion_cut(self, a, k):
        """Return the active criterion address and the size of its adjacent-entry certificate."""
        log = self.versions.get(a, ())
        pos = lambda entry: entry[0]
        left = bisect.bisect_left(log, k, key=pos)
        if left == 0:
            raise ValueError(f"No criterion for {a} before position {k}")
        # Exclude every declaration carried by the target itself. It takes effect only afterwards.
        right = bisect.bisect_right(log, k, lo=left, key=pos)
        return log[left - 1][1], 1 + (right < len(log))

    def join(self, cuts, how, rnd=None):
        """A record of the cut streams, joined without regard to how they stood in K."""
        names = [a for a in cuts for _ in range(cuts[a])]
        if how == "reverse":
            names = [a for a in reversed(list(cuts)) for _ in range(cuts[a])]
        elif how == "random":
            rnd.shuffle(names)
        at, C, ix = dict.fromkeys(cuts, 0), [], Index()
        for a in names:
            e = self.K[self.streams[a][at[a]]]
            at[a] += 1
            e = {"coord": {**e["coord"], "n": len(C)}, "payload": e["payload"]}
            ix.add(len(C), e)
            C.append(e)
        return Record(C, len(C), ix)

    def judged(self, k, criterion, cuts, how="declared", rnd=None):
        """Judge the recorded content under the criterion recovered from the version log."""
        return judge(self.join(cuts, how, rnd), criterion, self.K[k]["payload"])


def reads_order(s):
    """The bindings of a specification that read an order between streams."""
    return sorted(n for n, b in s["inputs"]["context"].items()
                  if not isinstance(b["from"], str) and len(b["from"]) > 1 and b["select"] in ("last", "first", "all", "map"))


def study_record(name, K):
    L, rows = Logs(K), {}
    for k, e in enumerate(K):
        c = e["coord"]
        if c["kind"] != "exec":
            continue
        a = c["abstraction"]
        addr, version_cost = L.criterion_cut(a, k)
        s = L.specs[addr]
        row = rows.setdefault((a, s["version"]), {
            "abstraction": a, "version": s["version"], "reads an order between streams": reads_order(s), "events": 0,
            "version recovered": 0, "true in every order": 0, "comparisons": 0, "streams": 0, "most per stream": 0,
            "cuts moved": 0, "verdicts changed": 0, "events with a changed verdict": 0})
        declared = lineages(s)
        cuts = {b: L.cut(b, k) for b in declared}
        rnd = random.Random(f"X33|{name}|{k}")
        row["events"] += 1
        # Only the agreement check uses the address stored on the event.
        row["version recovered"] += addr == c["criterion"]
        outcomes = [L.judged(k, s, cuts, how, rnd) for how in ("declared", "reverse", "random")]
        row["true in every order"] += all(result is True for result in outcomes)
        # Count the available neighbours at each proposed cut, independently of the search cost.
        used = [version_cost]
        used += [(cuts[b] > 0) + (cuts[b] < len(L.streams.get(b, ()))) for b in declared if b != a]
        row["comparisons"] += sum(used)
        row["streams"] += len(used)
        row["most per stream"] = max(row["most per stream"], *used)
        if row["reads an order between streams"]:
            continue
        changed = failed = 0
        for b in declared:
            for d in (-1, 1):
                if b != a and 0 <= cuts[b] + d <= len(L.streams.get(b, ())):
                    row["cuts moved"] += 1
                    try:
                        changed += L.judged(k, s, {**cuts, b: cuts[b] + d}) is False
                    except SpecError as exc:
                        # A displaced cut may remove an input used by the body. Preserve the diagnostic.
                        row.setdefault("evaluation failures", []).append({
                            "position": k, "stream": b, "shift": d, "error": type(exc).__name__, "message": str(exc)})
                        failed += 1
        if failed:
            row["events with an evaluation failure"] = row.get("events with an evaluation failure", 0) + 1
        row["verdicts changed"] += changed
        row["events with a changed verdict"] += changed > 0
    return sorted(rows.values(), key=lambda r: (r["abstraction"], r["version"]))


# ---- Part C: how few comparisons ----

def interleavings(sizes):
    """Every order of streams of these sizes, as sequences of lineages."""
    if not any(sizes.values()):
        yield ()
    for a in sizes:
        if sizes[a]:
            for rest in interleavings({**sizes, a: sizes[a] - 1}):
                yield (a,) + rest


def executed(name, order):
    """The record of a system whose abstractions are invoked in this order, or None if one admits nothing."""
    s, st = System(HERE / "systems" / name), MemoryStore()
    z0 = s.run(st, log=quiet, plan=[{"phase": 1}, {"phase": 2}])
    for a in order:
        if z0.execute(a)[0] != "admitted":
            return None
    return [dict(e) for e in read(st)]


def least(L, k, changes):
    """a, b and what each certificate of a comparisons still needs, for the payment at position k."""
    streams = {a: ns for a, ns in L.streams.items() if a != "payment"}
    true = {a: L.cut(a, k) for a in streams}
    worlds = [dict(zip(streams, n)) for n in itertools.product(*(range(len(ns) + 1) for ns in streams.values()))]

    def active(w):
        """The criterion in force when the streams stand at w before the payment."""
        return L.versions["payment"][min(w.get(changes, 0), len(L.versions["payment"]) - 1)][1]

    def verdict(w):
        P = L.join(w, "declared")
        return bool(judge(P, L.specs[active(w)], L.K[k]["payload"]))

    facts = [(a, j, j <= true[a]) for a in streams for j in range(1, len(streams[a]) + 1)]     # event j of a: before the payment?
    agree = lambda w, S: all((j <= w[a]) == before for a, j, before in S)
    declared = [b for b in lineages(L.specs[active(true)]) if b in streams] + ([changes] if changes else [])
    know_verdict = lambda S: all(verdict(w) for w in worlds if agree(w, S))
    know_inputs = lambda S: all(all(w[b] == true[b] for b in declared) for w in worlds if agree(w, S))

    def smallest(ok, start=()):
        rest = [f for f in facts if f not in start]
        for n in range(len(rest) + 1):
            found = [T for T in itertools.combinations(rest, n) if ok(start + T)]
            if found:
                return n, found
    a, certificates = smallest(know_verdict)
    b, _ = smallest(know_inputs)
    show = lambda S: sorted(f"{x} {j} {'before' if t else 'after'}" for x, j, t in S)
    return {"a": a, "b": b, "certificates": [{"comparisons": show(S), "still needed": smallest(know_inputs, S)[0]} for S in certificates]}


def part_c():
    out = {}
    for name, changes in (("consent", None), ("terms-governed", "governor"), ("terms-data", "terms")):
        sizes = {"consent": {"consent": 2, "payment": 1}}.get(name, {"party_1": 1, "party_2": 2, changes: 1, "payment": 1})
        rows = {}
        for order in interleavings(sizes):
            K = executed(name, order)
            if K is None:
                continue
            assert verify(K) == []
            L = Logs(K)
            k = L.streams["payment"][0]
            place = {x: L.cut(x, k) for x in L.streams if x != "payment"}
            key = json.dumps(place, sort_keys=True)
            # only a governing event changes the versions; in terms-data the criterion is the same throughout
            got = least(L, k, changes)
            assert rows.setdefault(key, {"place": place, **got, "orders": 0}) | {"orders": 0} == {"place": place, **got, "orders": 0}, "the place decides"
            rows[key]["orders"] += 1
        out[name] = [rows[x] for x in sorted(rows)]
    return out


def compute(log=print):
    records = {}
    for name, K in corpus.records():
        records[name] = study_record(name, K)
        log(f"{name}: {sum(r['events'] for r in records[name])} events")
    return records, part_c()


def summarize(records, c):
    rows = [(n, r) for n, rs in records.items() for r in rs]
    scope = [r for _, r in rows if not r["reads an order between streams"]]
    outside = [(n, r) for n, r in rows if r["reads an order between streams"]]
    place = lambda name, **p: next(r for r in c[name] if r["place"] == p)
    pairs = []
    for g in c["terms-governed"]:
        p = g["place"]
        d = [r for r in c["terms-data"] if (r["place"]["terms"], r["place"]["party_1"], r["place"]["party_2"]) == (p["governor"], p["party_1"], p["party_2"])]
        assert len(d) == 1
        pairs.append({"after the change": p["governor"] == 1, "party_2": p["party_2"], "governed": [g["a"], g["b"]], "data": [d[0]["a"], d[0]["b"]]})
    consent = place("consent", consent=2)
    needed = {x["comparisons"][0]: x["still needed"] for x in consent["certificates"]}
    before = [p for p in pairs if not p["after the change"]]
    moved = sum(r["cuts moved"] for r in scope)
    changed = sum(r["verdicts changed"] for r in scope)
    failed = sum(len(r.get("evaluation failures", ())) for r in scope)
    return {
        "P1": all(r["events"] == r["version recovered"] == r["true in every order"] for r in scope) and all(r["events"] == r["version recovered"] for _, r in outside),
        "P2": all(r["most per stream"] <= 2 for _, r in rows),
        "P3": any(r["verdicts changed"] for r in scope),
        "P4": consent["a"] == consent["b"] == 1 and needed == {"consent 1 before": 1, "consent 2 before": 0},
        "P5": all(p["governed"][1] == p["data"][1] for p in pairs if p["after the change"])
              and all(p["data"][1] - p["governed"][1] == (2 if p["party_2"] == 1 else 1) for p in before) and bool(before),
        "counts": {
            "records": len(records), "events": sum(r["events"] for _, r in rows), "events in the scope": sum(r["events"] for r in scope),
            "criteria": len(rows), "criteria that read an order between streams": len(outside),
            "outside the scope": [{"record": n, "abstraction": r["abstraction"], "version": r["version"], "events": r["events"],
                                   "verdict changes in some order": r["events"] - r["true in every order"]} for n, r in outside],
            "streams": sum(r["streams"] for _, r in rows), "comparisons": sum(r["comparisons"] for _, r in rows),
            "streams in the scope": sum(r["streams"] for r in scope),
            "comparisons in the scope": sum(r["comparisons"] for r in scope),
            "cuts moved": moved, "verdicts changed": changed, "verdicts unchanged": moved - changed - failed,
            "evaluation failures": failed,
            "events with an evaluation failure": sum(r.get("events with an evaluation failure", 0) for r in scope),
            "events with a changed verdict": sum(r["events with a changed verdict"] for r in scope),
            "terms": pairs}}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    records, c = compute()
    out = {"corpus.json": records, "least.json": c, "summary.json": summarize(records, c)}
    print(json.dumps(out["summary.json"], indent=1, ensure_ascii=False))
    files = {n: (json.dumps(x, indent=1, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8") for n, x in out.items()}
    sums = [f"{hashlib.sha256(files[n]).hexdigest()}  {n}" for n in sorted(files)]
    files["SHA256SUMS.txt"] = ("\n".join(sums) + "\n").encode("ascii")
    if args.check:
        bad = [n for n, data in files.items() if (RESULTS / n).read_bytes().replace(b"\r\n", b"\n") != data]
        print("results agree" if not bad else f"differ: {bad}")
        sys.exit(bool(bad))
    RESULTS.mkdir(exist_ok=True)
    for n, data in files.items():
        (RESULTS / n).write_bytes(data)


if __name__ == "__main__":
    main()
