"""Run the synchronized-passage study (DESIGN.md) and write its results.

    python experiments/passage/run.py                     # compute and write results/
    python experiments/passage/run.py --check             # the oracle and the agenda runs again, compared
    python experiments/passage/run.py --check --workers   # also the 90 runs by workers (a few minutes)
"""
import argparse
import hashlib
import json
import random
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.system import workers  # noqa: E402
from ztes.system.system import System  # noqa: E402

RESULTS = HERE / "results"
SYSTEMS = ("direct", "snapshot", "rhythm")
MEMBERS = ("m1", "m2", "m3", "m4")
SEEDS = range(1, 31)
N_MEMBERS = 4
NS, PS, RUNS, HORIZON = (2, 4, 8, 16), (0.5, 0.7, 0.9), 2000, 2 ** 20
quiet = lambda *_: None


# ---- Part A: executions on ZTES Minimal ----

def streams(C):
    out = {}
    for e in C:
        c = e["coord"]
        if c["kind"] == "exec" and c["abstraction"] != "profile":
            out.setdefault(c["abstraction"], []).append(e["payload"])
    return out


def run_agenda(name):
    s, st = System(str(ROOT / "examples/passage" / name)), MemoryStore()
    s.run(st, log=quiet)
    return [dict(e) for e in read(st)]


def run_workers(name, seed):
    rnd = random.Random(seed)
    s, st = System(str(ROOT / "examples/passage" / name)), MemoryStore()
    workers.run(s, st, log=quiet, hesitate=lambda: time.sleep(rnd.random() * 0.003), timeout=600.0)
    return [dict(e) for e in read(st)]


def summarize_runs(name, runs):
    canon = lambda x: json.dumps(x, sort_keys=True)
    rows = []
    for label, C in runs:
        h = streams(C)
        rows.append({"run": label, "events": len(C), "R2": verify(C) == [],
                     "members": canon({m: h.get(m, []) for m in MEMBERS}),
                     "merge": canon(h.get("merge", [])), "passage": canon(h.get("passage", []))})
    by_merge = {}
    for r in rows:
        by_merge.setdefault(r["merge"], set()).add(r["passage"])
    complete = lambda m: any(len(x["present"]) == N_MEMBERS for x in json.loads(m))
    out = {
        "system": name, "runs": len(rows),
        "R2_all": all(r["R2"] for r in rows),
        "member_streams_distinct": len({r["members"] for r in rows}),
        "merge_streams_distinct": len({r["merge"] for r in rows}),
        "passages_distinct": len({r["passage"] for r in rows}),
        "passages": sorted({r["passage"] for r in rows}),
        "passage_function_of_merge": all(len(v) == 1 for v in by_merge.values()),
        "passed_when_complete_round": all(json.loads(r["passage"]) for r in rows if complete(r["merge"]))
        if name != "direct" else None,
        "runs_with_complete_round": sum(1 for r in rows if complete(r["merge"])) if name != "direct" else None,
        "agenda": {k: rows[0][k] for k in ("events", "passage")},
    }
    return out


def part_a(with_workers=True, log=print):
    out = {}
    for name in SYSTEMS:
        runs = [("agenda", run_agenda(name))]
        if with_workers:
            for s in SEEDS:
                runs.append((f"workers-{s}", run_workers(name, s)))
                log(f"   {name} workers seed {s}: {len(runs[-1][1])} events")
        out[name] = summarize_runs(name, runs)
    return out


# ---- Part B: waiting time, the oracle ----

def rng_for(kind, n, p):
    seed = int.from_bytes(hashlib.sha256(f"X2|{kind}|{n}|{p}".encode()).digest()[:8], "big")
    return np.random.default_rng(seed)


def first_complete(kind, n, p, runs=RUNS, horizon=HORIZON, budget=8_000_000):
    """The round of the first complete round in each run (0 if none within the horizon)."""
    rng = rng_for(kind, n, p)
    result = np.zeros(runs, dtype=np.int64)
    alive = np.arange(runs)
    held = np.zeros((runs, n), dtype=bool)
    start = 0
    while alive.size and start < horizon:
        c = max(1, min(horizon - start, budget // (alive.size * n)))
        draws = rng.random((alive.size, c, n), dtype=np.float32) < p
        if kind == "holding":
            draws = np.logical_or.accumulate(draws, axis=1) | held[alive][:, None, :]
            held[alive] = draws[:, -1, :]
        full = draws.all(axis=2)
        hit = full.any(axis=1)
        first = full.argmax(axis=1)
        result[alive[hit]] = start + first[hit] + 1
        alive = alive[~hit]
        start += c
    return result


def expected(kind, n, p):
    if kind == "memoryless":
        return p ** (-n)
    q, total, k = 1 - p, 0.0, 0
    while True:
        term = 1 - (1 - q ** k) ** n
        total += term
        if term < 1e-15:
            return total
        k += 1


def part_b():
    rows = []
    for kind in ("memoryless", "holding"):
        for n in NS:
            for p in PS:
                r = first_complete(kind, n, p)
                ok = r[r > 0]
                mean = float(ok.mean())
                se = float(ok.std(ddof=1) / np.sqrt(ok.size))
                e = expected(kind, n, p)
                rows.append({"kind": kind, "n": n, "p": p, "runs": RUNS, "passed": int(ok.size),
                             "mean": round(mean, 4), "se": round(se, 4), "expected": round(e, 4),
                             "z": round((mean - e) / se, 3) if se > 0 else 0.0,
                             "median": float(np.median(ok)), "max": int(ok.max())})
    return rows


def summarize(a, b):
    mem = [r for r in b if r["kind"] == "memoryless"]
    hold = [r for r in b if r["kind"] == "holding"]
    return {
        "A0": all(a[s]["R2_all"] and a[s]["member_streams_distinct"] == 1 for s in a),
        "A1": a["rhythm"]["merge_streams_distinct"] == 1 and a["rhythm"]["passages_distinct"] == 1,
        "A2": a["snapshot"]["passage_function_of_merge"],
        "A2_counts": [a["snapshot"]["merge_streams_distinct"], a["snapshot"]["passages_distinct"]],
        "A3_direct_passages_distinct": a["direct"]["passages_distinct"],
        "A4": all(a[s]["passed_when_complete_round"] for s in ("snapshot", "rhythm")),
        "B1": all(abs(r["z"]) <= 4 for r in mem),
        "B2": all(abs(r["z"]) <= 4 for r in hold),
        "B3": all(r["passed"] == r["runs"] for r in b),
        "B_means": {f"{r['kind']} n={r['n']} p={r['p']}": [r["mean"], r["expected"]] for r in b},
    }


def dump(path, x):
    path.write_text(json.dumps(x, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--workers", action="store_true", help="with --check: also the runs by workers")
    args = ap.parse_args()
    b = part_b()
    if args.check:
        stored_a = json.loads((RESULTS / "ztes.json").read_text(encoding="utf-8"))
        stored_b = json.loads((RESULTS / "oracle.json").read_text(encoding="utf-8"))
        bad = [] if json.loads(json.dumps(b)) == stored_b else ["oracle.json"]
        if args.workers:
            a = part_a(True, log=quiet)
            if json.loads(json.dumps(a)) != stored_a:
                bad.append("ztes.json")
        else:
            for name in SYSTEMS:
                C = run_agenda(name)
                h = streams(C)
                got = {"events": len(C), "passage": json.dumps(h.get("passage", []), sort_keys=True)}
                if got != stored_a[name]["agenda"] or verify(C):
                    bad.append(f"ztes.json agenda {name}")
        print("all results agree" if not bad else f"differ: {bad}")
        sys.exit(1 if bad else 0)
    a = part_a(True)
    summary = summarize(a, b)
    RESULTS.mkdir(exist_ok=True)
    out = {"ztes.json": a, "oracle.json": b, "summary.json": summary}
    for f, x in out.items():
        dump(RESULTS / f, x)
    sums = "".join(f"{hashlib.sha256((RESULTS / f).read_bytes()).hexdigest()}  {f}\n" for f in sorted(out))
    (RESULTS / "SHA256SUMS.txt").write_text(sums, encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
