"""Why cuOpt's tours turn random above some size: where the threshold lies on a T4, and whether it
moves on GPUs with more shared memory per multiprocessor (L4, A100).

    python examples/gpu-tour/tsplib_diag.py --keys C:\\oee\\keys\\modal.env --data data\\tsplib --out C:\\oee\\gpu-runs\\tsplib-diag-1

1. On a T4, the first k cities of pcb3038 for k = 2000, 2200, 2400, 2600, 2800, 60 s each, against
   the nearest-neighbour tour of the same cities (computed here; cuOpt optimising should be well
   below it, a random tour far above).
2. pcb3038 and rl5915, all cities, n/40 s, on an L4 and on an A100 (the T4 gave random tours there).
The checks of tsplib_bench.py come first; every tour is judged here. Written: OUT.raw.jsonl, OUT.json,
OUT.txt, DONE.txt.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import tsplib  # noqa: E402
import tsplib_bench  # noqa: E402

PREFIXES = [2000, 2200, 2400, 2600, 2800]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    if Path(str(out) + ".json").exists():
        sys.exit(f"{out}.json exists: choose a new name")
    out.parent.mkdir(parents=True, exist_ok=True)
    inst = tsplib_bench.preflight(Path(a.data), ["pcb3038", "rl5915"])
    pcb = inst["pcb3038"]
    jobs = []      # (gpu, name, xy, kind, limit, reference, what the reference is)
    for k in PREFIXES:
        xy = pcb["xy"][:k]
        nn = tsplib.length(xy, tsplib.nearest_neighbour(xy, pcb["kind"]), pcb["kind"])
        jobs.append(("T4", f"pcb3038[:{k}]", xy, pcb["kind"], 60, nn, "nearest neighbour"))
        print(f"pcb3038[:{k}]: nearest-neighbour tour {nn}")
    for gpu in ("L4", "A100"):
        for name in ("pcb3038", "rl5915"):
            i = inst[name]
            jobs.append((gpu, name, i["xy"], i["kind"], round(i["n"] / 40), i["optimum"], "optimum"))
    k = tsplib_bench.keys(a.keys)
    for n in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[n] = k[n]
    import modal
    from modal_app import app, solve_coords, solve_coords_a100, solve_coords_l4
    fn = {"T4": solve_coords, "L4": solve_coords_l4, "A100": solve_coords_a100}
    raw, rows, t0 = Path(str(out) + ".raw.jsonl"), [], time.time()
    with modal.enable_output():
        with app.run():
            handles = [(j, fn[j[0]].spawn(j[1], j[2], j[3], [j[4]], 0)) for j in jobs]
            for (gpu, name, xy, kind, lim, ref, what), h in handles:
                try:
                    res = h.get()
                except Exception as e:                      # noqa: BLE001 — reported, the rest go on
                    print(f"{gpu} {name}: the call failed: {e!r}"[:300])
                    rows.append({"asked_gpu": gpu, "name": name, "ok": False, "why": repr(e)[:300]})
                    continue
                with raw.open("a", encoding="utf8") as fh:
                    fh.write(json.dumps({"asked_gpu": gpu, "result": res}) + "\n")
                r = res[0]
                ok, length, why = tsplib.judge(r["tour"], xy, kind) if r["tour"] else (False, -1, r["error"] or r["message"])
                row = {"asked_gpu": gpu, "gpu": r["gpu"], "name": name, "n": len(xy), "limit": lim, "ok": ok,
                       "length": length if ok else None, "reference": ref, "reference_is": what,
                       "vs_reference": round((length - ref) / ref * 100, 2) if ok else None, "why": why,
                       "objective": r["objective"], "status": r["status"], "seconds": r["seconds"],
                       "init_seconds": r["init_seconds"], "matrix_as": r["matrix_as"]}
                rows.append(row)
                print(f"[{time.time() - t0:5.0f} s] {r['gpu']:22} {name:14} {lim:4} s: "
                      + (f"{length}, {row['vs_reference']:+.2f}% against the {what}" if ok else f"refused ({why})"))
    Path(str(out) + ".json").write_text(json.dumps(rows, indent=1), encoding="utf8")
    lines = [f"{'GPU':6} {'instance':14} {'n':>5} {'limit':>5} {'length':>9} {'reference':>10} {'difference':>11}"]
    for r in rows:
        if r.get("n"):
            d = f"{r['vs_reference']:+.2f}%" if r["ok"] else "refused"
            lines.append(f"{r['asked_gpu']:6} {r['name']:14} {r['n']:5} {r['limit']:5} {str(r['length']):>9} "
                         f"{r['reference']:>10} {d:>11}  ({r['reference_is']})")
    text = "\n".join(lines)
    Path(str(out) + ".txt").write_text(text + "\n", encoding="utf8")
    print("\n" + text)
    (out.parent / "DONE.txt").write_text(f"{out.name}: {len(rows)} results\n", encoding="utf8")


if __name__ == "__main__":
    main()
