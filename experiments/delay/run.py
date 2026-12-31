"""Run study X32, delay is latency (DESIGN.md), and write its results.

    python experiments/delay/run.py            # compute and write results/ (about a quarter of an hour)
    python experiments/delay/run.py --check    # compute again and compare with results/
    python experiments/delay/run.py --fast     # with --check: without split-witness-full and with 5 seeds, not compared
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT), str(HERE)]

import order  # noqa: E402
from copies import Copies, content, quiet, streams  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.system.system import System  # noqa: E402

RESULTS = HERE / "results"
SEEDS = range(1, 41)
# system → (group, the lineages with one writer besides the boundary streams, runs with one worker, with two and crashes)
SYSTEMS = {
    "examples/factorization": ("determinate", (), 20, 20),
    "examples/payment": ("determinate", (), 20, 20),
    "examples/inheritance/witness": ("determinate", (), 20, 20),
    "examples/passage/rhythm": ("determinate", (), 20, 20),
    "experiments/e1-loop/while-do": ("determinate", (), 20, 20),
    "experiments/e2-end/iteration": ("determinate", (), 20, 20),
    "experiments/e4-demand/sparse": ("determinate", (), 20, 20),
    "experiments/e4-demand/cycle": ("determinate", (), 20, 20),
    "experiments/e6-decomposition/split-witness-full": ("determinate", (), 3, 0),
    "examples/prime-witnesses": ("context", ("goldbach", "twins"), 20, 20),
    "examples/passage/snapshot": ("latest", ("merge",), 20, 20),
    "examples/passage/direct": ("latest", ("passage",), 40, 0),   # no determinate lineage,
    "experiments/delay/systems/snapshot-named": ("named", ("merge",), 20, 20),
}
WRITER = {"examples/passage/snapshot": "merge", "examples/passage/direct": "passage"}
CRASHES = 5


def agenda(path):
    s, st = System(ROOT / path), MemoryStore()
    s.run(st, log=quiet, plan=[{"phase": 1}, {"phase": 2}, {"phase": 3}])
    return streams(read(st))


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True).encode()).hexdigest()[:12]


def one_run(path, single, workers, seed, reference):
    """One run over copies and everything that is checked after it."""
    k = Copies(System(ROOT / path), single, workers)
    n = k.run(seed, crashes=CRASHES if workers == 2 else 0)
    held = [streams(read(c.store)) for c in k.copies]
    full = [c.name for c in k.copies if verify(c.record())]
    judged = [c.name for c in k.copies if verify(c.record(), judgments_only=True)]
    of = {}                                                          # the messages of every stream, from the first copy
    for a, j in k.copies[0].log:
        of.setdefault(a, []).append(k.copies[0].sent[a, j])
    addresses = [(a, j) for a in of for j in range(1, len(of[a]) + 1)]
    return {"seed": seed, "workers": workers, **n, "events": len(addresses),
            "copies": len(k.copies), "orders": len({tuple(c.log) for c in k.copies}),
            "two contents": sum(len(v) > 1 for v in k.written.values()),
            "copies agree": all(h == held[0] for h in held), "as the agenda": held[0] == reference,
            "streams": {a: digest(v) for a, v in sorted(held[0].items())},
            "copies that fail the full replay": sorted(set(full)), "copies with a judgment that fails": sorted(set(judged)),
            "events that fail on their reads": sum(not order.on_reads(k.initial, of, e) for e in addresses)}


def part_b(fast=False, log=print):
    out = {}
    for path, (group, single, ones, twos) in SYSTEMS.items():
        if fast and "split" in path:
            continue
        ref = agenda(path)
        rows = [one_run(path, single, w, s, ref) for w, runs in ((1, ones), (2, twos)) for s in SEEDS[:5 if fast else runs]
                if runs]
        out[path] = {"group": group, "runs": rows}
        log(f"{path}: {len(rows)} runs, {rows[0]['events']} events, agenda {sum(r['as the agenda'] for r in rows)}, "
            f"two contents {sum(r['two contents'] for r in rows)}, failing copies {sum(bool(r['copies with a judgment that fails']) for r in rows)}")
    return out


def small(name, workers=1, single=()):
    """Every sequence of steps of a small system, its final sets of events, and Lemma 12 on each of them."""
    k = Copies(System(HERE / "systems" / name), single, workers)
    x = order.Explorer(k)
    finals, states = x.run()
    out = {"sequences": sum(finals.values()), "states": states, "final sets": [], "sequences with two contents": 0, "two contents at": []}
    sets = {}
    for f, n in finals.items():
        double = sorted({a for (a, _), xs in x.contents(f).items() if len({content(x.store[y]) for y in xs}) > 1})
        if double:
            out["sequences with two contents"] += n
            out["two contents at"] = sorted(set(out["two contents at"]) | set(double))
            continue
        s = x.streams(f)
        key = tuple((a, tuple(content(m) for m in ms), tuple(tuple(sorted(m.reads.items())) for m in ms)) for a, ms in sorted(s.items()))
        sets.setdefault(key, [0, s])[0] += n
    for key in sorted(sets):
        n, s = sets[key]
        e = order.Set(k.initial, s)
        out["final sets"].append({
            "sequences": n, "payloads": {a: [{f: v for f, v in m.payload.items() if f != "specifications"} for m in ms] for a, ms in sorted(s.items())},
            "reads": {f"{a} {j}": s[a][j - 1].reads for a, j in e.E},
            "on their reads": all(order.on_reads(k.initial, s, a) for a in e.E), **e.study()})
    return out


PART_C = ("change-foreign", "change-own")
PART_D = ("withdrawal-latest", "withdrawal-open", "withdrawal-account", "withdrawal-agreement", "withdrawal-agreement-pass",
          "withdrawal-agreement-silent", "withdrawal-compensation", "withdrawal-successor", "withdrawal-successor-stopped")


def parts_cd(log=print):
    out = {name: small(name) for name in PART_C + PART_D}
    out["withdrawal-account, two workers for account"] = two_accounts()
    out["withdrawal-agreement, two workers for every lineage"] = small("withdrawal-agreement", workers=2)
    for name, r in out.items():
        log(f"{name}: {r['sequences']} sequences, {r['states']} states, {len(r['final sets'])} final sets, "
            f"two contents in {r['sequences with two contents']}")
    return out


def two_accounts():
    """withdrawal-account with a second worker for `account` alone."""
    return small("withdrawal-account", workers=2, single=("request_p", "request_q", "p", "q"))


def summarize(a, b, cd):
    runs = lambda *groups: [r for v in b.values() if v["group"] in groups for r in v["runs"]]
    det = runs("determinate")
    sets = lambda name: cd[name]["final sets"]
    paid = lambda f: [w for w in "pq" if f["payloads"].get(w)]
    valid_all = lambda f: f["orders"] == f["valid"] > 0
    streams_of = lambda path, lin: {r["streams"].get(lin) for r in b[path]["runs"]}
    fails = {p: [r["copies with a judgment that fails"] for r in b[p]["runs"]] for p in WRITER}
    every = [f for r in cd.values() for f in r["final sets"]]
    both_acts = lambda f: bool(f["payloads"].get("a")) and bool(f["payloads"].get("b"))

    def replaced(f):
        """The withdrawal of a request that account_1 has not entered is compensated exactly when both are recorded."""
        two, first = len(paid(f)) == 2, f["payloads"].get("account_1", [{}])[0].get("who")
        return len(paid(f)) >= 1 and [r["of"] for r in f["payloads"].get("refund", [])] == ([w for w in "pq" if w != first] if two else [])

    both = lambda name: sum(f["sequences"] for f in sets(name) if len(paid(f)) == 2)
    return {
        "P1": a["lemma"]["disagreements"] == 0 and a["control"]["acyclic without a Valid order"] > 0,
        "P2": all(r["events that fail on their reads"] == 0 for v in b.values() for r in v["runs"]) and all(f["on their reads"] for f in every),
        "P3": all(r["copies agree"] and r["as the agenda"] and r["two contents"] == 0 and not r["copies that fail the full replay"] for r in det)
              and any(r["orders"] > 1 for r in det),
        "P4": all(not r["copies with a judgment that fails"] and r["copies agree"] for r in runs("context", "named"))
              and len(streams_of("examples/prime-witnesses", "goldbach")) > 1
              and all(all(WRITER[p] not in f for f in fs) and any(fs) for p, fs in fails.items()),
        "P5": any(both_acts(f) for f in sets("change-foreign")) and all((f["valid"] == 0) == both_acts(f) for f in sets("change-foreign"))
              and all(valid_all(f) for f in sets("change-own")),
        "P6": all(cd[n]["sequences"] == 6 and both(n) == 4 for n in ("withdrawal-open", "withdrawal-latest"))
              and all(valid_all(f) for f in sets("withdrawal-open")) and all((f["valid"] == 0) == (len(paid(f)) == 2) for f in sets("withdrawal-latest")),
        "P7": all(valid_all(f) for n in PART_D[2:] for f in sets(n))
              and all(paid(f) == [f["payloads"]["account"][0]["who"]] for f in sets("withdrawal-account"))
              and [paid(f) for n in PART_D[3:6] for f in sets(n)] == [["p"], ["q"], []]
              and all((len(paid(f)) == 2) == bool(f["payloads"].get("refund")) and all(r["of"] == "q" for r in f["payloads"].get("refund", []))
                      for f in sets("withdrawal-compensation")),
        "P8": cd["withdrawal-account, two workers for account"]["two contents at"] == ["account"]
              and cd["withdrawal-agreement, two workers for every lineage"]["sequences with two contents"] == 0,
        "P9": all(f["acyclic"] == (f["valid"] > 0) and f["valid are the linear extensions of →"] for f in every),
        "P10": any(len(paid(f)) == 2 for f in sets("withdrawal-successor"))
               and all(replaced(f) for f in sets("withdrawal-successor"))
               and all(len(paid(f)) == 1 and not f["payloads"].get("refund") and not f["payloads"].get("account_1")
                       and paid(f) == [f["payloads"]["account_2"][0]["who"]] for f in sets("withdrawal-successor-stopped"))
               and all(cd[n]["sequences with two contents"] == 0 for n in PART_D[7:]) and all(valid_all(f) for n in PART_D[7:] for f in sets(n)),
        "counts": {
            "runs over copies": sum(len(v["runs"]) for v in b.values()), "runs of determinate systems": len(det),
            "crashes": sum(r["crashes"] for v in b.values() for r in v["runs"]),
            "runs with copies in different orders": sum(r["orders"] > 1 for r in det),
            "events judged on their reads": sum(r["events"] for v in b.values() for r in v["runs"]),
            "streams of goldbach": len(streams_of("examples/prime-witnesses", "goldbach")),
            "runs in which another copy fails": {p: sum(bool(f) for f in fs) for p, fs in fails.items()},
            "final sets with a cycle": sum(not f["acyclic"] for f in every), "final sets": len(every),
            "sequences": {n: cd[n]["sequences"] for n in cd},
            "sequences in which both are admitted": {n: both(n) for n in ("withdrawal-latest", "withdrawal-open", "withdrawal-compensation")}},
    }


def dump(name, x):
    (RESULTS / name).write_text(json.dumps(x, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--fast", action="store_true")
    args = ap.parse_args()
    a = {"lemma": order.abstract(), "control": order.joint()}
    print("Part A:", a)
    b, cd = part_b(args.fast), parts_cd()
    out = {"lemma12.json": a, "copies.json": b, "small.json": cd, "summary.json": summarize(a, b, cd)}
    print(json.dumps(out["summary.json"], indent=1, ensure_ascii=False))
    if args.fast:
        sys.exit(0 if all(v for k, v in out["summary.json"].items() if k != "counts") else 1)
    if args.check:
        bad = [n for n, x in out.items() if json.loads((RESULTS / n).read_text(encoding="utf-8")) != json.loads(json.dumps(x))]
        print("results agree" if not bad else f"differ: {bad}")
        sys.exit(bool(bad))
    RESULTS.mkdir(exist_ok=True)
    for n, x in out.items():
        dump(n, x)
    sums = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in sorted(RESULTS.glob("*.json"))]
    (RESULTS / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n")


if __name__ == "__main__":
    main()
