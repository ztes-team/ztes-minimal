"""Rounds of windows on a large tour: stretches of consecutive cities re-solved as open paths on T4s,
each kept only if shorter, the whole tour judged after every round.

    python examples/gpu-tour/tsplib_windows.py --keys C:\\oee\\keys\\modal.env --data data\\tsplib --name usa13509 --start data\\usa13509-round0.json --out C:\\oee\\gpu-runs\\windows-usa-1

The start tour is a JSON list of cities (the tour from parts, split-usa-1). In round r the tour is
rotated by offsets[r] and cut into k stretches below the T4's threshold; each stretch goes to its own
T4 as an open path between its own first and last city, with --perms numberings. The shortest admitted
path of a stretch replaces it only if it is shorter (admitted: from the same first to the same last
city through the same cities once). The offsets are counted from the start tour's first city and default
to half a stretch (the windows straddle the seams of the parts) and then none (the parts themselves). After each round the whole tour is judged and must equal the old
length minus the gains. Written: OUT.raw.jsonl (every path and the tour after each round), OUT.json,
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

import decompose  # noqa: E402
import tsplib  # noqa: E402
import tsplib_bench  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--start", required=True)
    p.add_argument("--k", type=int, default=8)
    p.add_argument("--offsets", default="half,0", help="per round: 'half' (half a stretch) or a number")
    p.add_argument("--limit", type=int, default=200)
    p.add_argument("--perms", type=int, default=2)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    if Path(str(out) + ".json").exists():
        sys.exit(f"{out}.json exists: choose a new name")
    out.parent.mkdir(parents=True, exist_ok=True)
    inst = tsplib_bench.preflight(Path(a.data), [a.name])[a.name]
    xy, kind, opt = inst["xy"], inst["kind"], inst["optimum"]
    tour = json.loads(Path(a.start).read_text(encoding="utf8"))
    ok, length, why = tsplib.judge(tour, xy, kind)
    if not ok:
        sys.exit(f"the start tour is refused: {why}")
    n, stretch = len(xy), len(xy) / a.k
    if stretch > 2200:
        sys.exit(f"stretches of {stretch:.0f} cities, above the T4's threshold")
    offsets = [round(stretch / 2) if o == "half" else int(o) for o in a.offsets.split(",")]
    print(f"start {length}, {(length - opt) / opt * 100:.2f}% above the optimum; {len(offsets)} rounds of {a.k} "
          f"windows x {a.perms} numberings at {a.limit} s: about "
          f"{len(offsets) * a.k * a.perms * a.limit / 3600:.1f} GPU-hours of solving")
    k_ = tsplib_bench.keys(a.keys)
    for v in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[v] = k_[v]
    import modal
    from modal_app import app, solve_part
    raw, rounds, t0 = Path(str(out) + ".raw.jsonl"), [], time.time()
    with modal.enable_output():
        with app.run():
            for r_no, off in enumerate(offsets, 1):
                rotated, spans = decompose.windows(tour, a.k, off)
                handles = []
                for w, (lo, hi) in enumerate(spans):
                    seg = rotated[lo:hi]
                    for perm in range(a.perms):
                        handles.append((w, perm, solve_part.spawn(f"{a.name}/r{r_no}/w{w}", [xy[c] for c in seg], kind,
                                                                  0, len(seg) - 1, [a.limit], perm)))
                best, log = {}, []
                for w, perm, h in handles:
                    lo, hi = spans[w]
                    seg = rotated[lo:hi]
                    try:
                        r = h.get()[0]
                    except Exception as e:                  # noqa: BLE001
                        print(f"round {r_no} window {w} perm {perm}: the call failed: {e!r}"[:300])
                        continue
                    path = [seg[j] for j in r["path"]]
                    good = decompose.path_ok(path, seg, seg[0], seg[-1])
                    new = decompose.path_length(xy, path, kind) if good else None
                    old = decompose.path_length(xy, seg, kind)
                    log.append({"round": r_no, "window": w, "perm": perm, "ok": good, "old": old, "new": new,
                                "seconds": r["seconds"], "error": r["error"] or r["message"], "path": path})
                    print(f"[{time.time() - t0:5.0f} s] round {r_no} window {w} ({len(seg)} cities) perm {perm}: "
                          + (f"{old} -> {new} ({new - old:+d})" if good else f"refused ({r['error'] or r['message']})"))
                    if good and new < old and (w not in best or new < best[w][0]):
                        best[w] = (new, path)
                gains = 0
                for w, (new, path) in best.items():
                    lo, hi = spans[w]
                    gains += decompose.path_length(xy, rotated[lo:hi], kind) - new
                    rotated[lo:hi] = path
                ok, new_length, why = tsplib.judge(rotated, xy, kind)
                if not ok or new_length != length - gains:
                    sys.exit(f"round {r_no}: the judged tour ({new_length} {why}) is not the old one minus the gains")
                tour, length = rotated[n - off % n:] + rotated[:n - off % n], new_length   # back to the start's rotation
                gap = (length - opt) / opt * 100
                rounds.append({"round": r_no, "offset": off, "accepted": sorted(best), "gain": gains,
                               "length": length, "gap": round(gap, 3)})
                print(f"round {r_no}: {len(best)} of {a.k} windows shorter, gain {gains}; tour {length}, {gap:.2f}% above the optimum")
                with raw.open("a", encoding="utf8") as fh:
                    fh.write(json.dumps({"round": r_no, "offset": off, "paths": log, "tour": tour}) + "\n")
    Path(str(out) + ".json").write_text(json.dumps(rounds, indent=1), encoding="utf8")
    text = "\n".join(f"round {r['round']} (offset {r['offset']}): windows kept {r['accepted']}, gain {r['gain']}, "
                     f"tour {r['length']}, {r['gap']:.2f}% above the optimum {opt}" for r in rounds)
    Path(str(out) + ".txt").write_text(text + "\n", encoding="utf8")
    print("\n" + text)
    (out.parent / "DONE.txt").write_text(f"{out.name}: {len(rounds)} rounds\n", encoding="utf8")


if __name__ == "__main__":
    main()
