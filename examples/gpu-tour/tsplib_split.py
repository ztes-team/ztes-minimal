"""A TSPLIB tour from parts: the cities split into k parts below cuOpt's threshold, each part an open
path on its own T4 (entry and exit fixed by the seams), the paths joined and the whole tour judged.

    python examples/gpu-tour/tsplib_split.py --keys C:\\oee\\keys\\modal.env --data data\\tsplib --name pr1002 --parts 2,4 --out C:\\oee\\gpu-runs\\split-pr1002-1

For every k, part, numbering and time limit one path; per k and limit the tour joins, for each part,
its shortest admitted path (best of the numberings) and, apart, the paths of numbering 0 alone. A
path is admitted when it runs from the part's entry to its exit through every city of the part once;
the joined tour is judged again as a whole. Written: OUT.raw.jsonl, OUT.json, OUT.txt, DONE.txt.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import decompose  # noqa: E402
import tsplib  # noqa: E402
import tsplib_bench  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--parts", default="2,4")
    p.add_argument("--limits", default="25,100")
    p.add_argument("--perms", type=int, default=2)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    if Path(str(out) + ".json").exists():
        sys.exit(f"{out}.json exists: choose a new name")
    out.parent.mkdir(parents=True, exist_ok=True)
    inst = tsplib_bench.preflight(Path(a.data), [a.name])[a.name]
    xy, kind, opt = inst["xy"], inst["kind"], inst["optimum"]
    limits = [int(x) for x in a.limits.split(",")]
    plans = {}
    for k in (int(x) for x in a.parts.split(",")):
        t = time.time()
        parts = decompose.order(decompose.split(range(len(xy)), xy, k), xy)
        sm = decompose.seams(parts, xy, kind)
        if max(len(q) for q in parts) > 2200:
            sys.exit(f"{k} parts: a part of {max(len(q) for q in parts)} cities, above the T4's threshold")
        plans[k] = (parts, sm)
        print(f"{k} parts of {[len(q) for q in parts]} cities, seams chosen in {time.time() - t:.1f} s")
    jobs = [(k, i, perm) for k in plans for i in range(k) for perm in range(a.perms)]
    print(f"{len(jobs)} calls, limits {limits} s, about {len(jobs) * sum(limits) / 3600:.2f} GPU-hours of solving")
    k_ = tsplib_bench.keys(a.keys)
    for n in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[n] = k_[n]
    import modal
    from modal_app import app, solve_part
    raw, paths, t0 = Path(str(out) + ".raw.jsonl"), [], time.time()
    with modal.enable_output():
        with app.run():
            handles = []
            for k, i, perm in jobs:
                part, (entry, exit_) = plans[k][0][i], plans[k][1][i]
                local = {c: j for j, c in enumerate(part)}
                handles.append(((k, i, perm), solve_part.spawn(f"{a.name}/{k}/{i}", [xy[c] for c in part], kind,
                                                               local[entry], local[exit_], limits, perm)))
            for (k, i, perm), h in handles:
                part, (entry, exit_) = plans[k][0][i], plans[k][1][i]
                try:
                    res = h.get()
                except Exception as e:                      # noqa: BLE001
                    print(f"k={k} part {i} perm {perm}: the call failed: {e!r}"[:300])
                    continue
                for r in res:
                    r["path"] = [part[j] for j in r["path"]]
                    ok = decompose.path_ok(r["path"], part, entry, exit_)
                    r.update(k=k, part=i, ok=ok, length=decompose.path_length(xy, r["path"], kind) if ok else None)
                    paths.append(r)
                    print(f"[{time.time() - t0:5.0f} s] k={k} part {i} ({len(part)} cities) perm {perm} "
                          f"limit {r['time_limit']} s: " + (f"path {r['length']}" if ok else
                                                           f"refused ({r['error'] or r['message'] or 'not a path from entry to exit'})"))
                with raw.open("a", encoding="utf8") as fh:
                    fh.write(json.dumps({"k": k, "part": i, "perm": perm, "result": res}) + "\n")
    rows, lines = [], [f"{a.name}: optimum {opt}; whole-tour runs for comparison are in tsplib-1"]
    for k, (parts, sm) in plans.items():
        for lim in limits:
            for which in ("perm 0", f"best of {a.perms}"):
                chosen = []
                for i in range(k):
                    c = [r for r in paths if r["k"] == k and r["part"] == i and r["time_limit"] == lim and r["ok"]
                         and (which != "perm 0" or r["perm"] == 0)]
                    chosen.append(min(c, key=lambda r: r["length"]) if c else None)
                if None in chosen:
                    rows.append({"k": k, "limit": lim, "which": which, "ok": False})
                    lines.append(f"k={k} limit {lim:4} s {which:10}: a part has no admitted path")
                    continue
                tour = decompose.join([r["path"] for r in chosen])
                ok, length, why = tsplib.judge(tour, xy, kind)
                inner = sum(r["length"] for r in chosen)
                row = {"k": k, "limit": lim, "which": which, "ok": ok, "length": length if ok else None,
                       "gap": round((length - opt) / opt * 100, 3) if ok else None, "paths": inner,
                       "seam_edges": length - inner if ok else None, "why": why}
                rows.append(row)
                lines.append(f"k={k} limit {lim:4} s {which:10}: " + (f"{length}  gap {row['gap']:.2f}%  "
                             f"(paths {inner} + seam edges {row['seam_edges']})" if ok else f"refused: {why}"))
    Path(str(out) + ".json").write_text(json.dumps({"rows": rows, "paths": [
        {x: r.get(x) for x in ("k", "part", "perm", "time_limit", "ok", "length", "status", "objective",
                               "message", "error", "seconds", "init_seconds")} for r in paths]}, indent=1), encoding="utf8")
    text = "\n".join(lines)
    Path(str(out) + ".txt").write_text(text + "\n", encoding="utf8")
    print("\n" + text)
    (out.parent / "DONE.txt").write_text(f"{out.name}: {len(rows)} tours\n", encoding="utf8")


if __name__ == "__main__":
    main()
