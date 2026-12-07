"""cuOpt on a ladder of TSPLIB instances, 200 to 5915 cities (13509 on request), against their optima.

    python examples/gpu-tour/tsplib_bench.py --keys C:\\oee\\keys\\modal.env --data data\\tsplib --out C:\\oee\\gpu-runs\\tsplib-1

First, without any GPU, the data are checked: every .tsp file of the ladder must have the SHA-256 of
tsplib.LADDER, and the judge must give TSPLIB's optimum on each optimal tour found in --data
(pcb442, pr1002, pr2392). Only then the calls go out: one call per instance and numbering (0 as
given, 1.. shuffled), each solving at every time limit in turn (n/40 s and n/10 s by default, never
under 2 s), the largest instances first, up to Modal's ten GPUs at once. Every tour is judged again
here (a permutation, its length by TSPLIB's metric) and compared with the optimum.

Written: OUT.raw.jsonl (each call as it ends, so a broken run keeps what it got), OUT.json (one row
per instance, limit and numbering, without the tours), OUT.txt (the table), and DONE.txt.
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

DEFAULT = [k for k in tsplib.LADDER if k != "usa13509"]


def keys(path):
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def preflight(data, names):
    """The instances, parsed, after the checks; or SystemExit naming what failed."""
    inst = {}
    for name in names:
        f = data / f"{name}.tsp"
        if not f.exists():
            sys.exit(f"missing {f}")
        text = f.read_text(encoding="utf8")
        n, opt, digest = tsplib.LADDER[name]
        if tsplib.sha256(text) != digest:
            sys.exit(f"{f}: not the copy that was checked (SHA-256 differs)")
        p = tsplib.parse(text)
        if p["n"] != n:
            sys.exit(f"{f}: {p['n']} cities, expected {n}")
        inst[name] = dict(p, optimum=opt)
    checked = 0
    for name, opt in tsplib.CHECK_TOURS.items():
        t, s = data / f"{name}.opt.tour", data / f"{name}.tsp"
        if t.exists() and s.exists():
            p = tsplib.parse(s.read_text(encoding="utf8"))
            ok, length, why = tsplib.judge(tsplib.parse_tour(t.read_text(encoding="utf8")), p["xy"], p["kind"])
            if not ok or length != opt:
                sys.exit(f"the judge gives {length} {why} on {t.name}, TSPLIB's optimum is {opt}: metric wrong")
            print(f"metric check: {name}.opt.tour = {length} = TSPLIB's optimum")
            checked += 1
    if not checked:
        sys.exit(f"no optimal tour in {data} to check the metric against")
    return inst


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--names", default=",".join(DEFAULT))
    p.add_argument("--perms", type=int, default=4)
    p.add_argument("--factors", default="40,10", help="time limits n/f seconds")
    p.add_argument("--min-limit", type=int, default=2)
    p.add_argument("--out", required=True, help="path prefix of the results")
    a = p.parse_args()
    out = Path(a.out)
    if Path(str(out) + ".json").exists():
        sys.exit(f"{out}.json exists: choose a new name")
    out.parent.mkdir(parents=True, exist_ok=True)
    names = [x for x in a.names.split(",") if x]
    inst = preflight(Path(a.data), names)
    factors = [int(x) for x in a.factors.split(",")]
    limits = {k: [max(a.min_limit, round(v["n"] / f)) for f in factors] for k, v in inst.items()}
    calls = sorted(((k, perm) for k in inst for perm in range(a.perms)), key=lambda c: -inst[c[0]]["n"])
    gpu_s = sum(sum(limits[k]) for k, _ in calls)
    print(f"{len(inst)} instances, {len(calls)} calls, about {gpu_s / 3600:.1f} GPU-hours of solving "
          f"(plus loading); limits: " + ", ".join(f"{k} {limits[k]}" for k in inst))
    k = keys(a.keys)
    for n in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[n] = k[n]
    import modal
    from modal_app import app, solve_coords
    raw = Path(str(out) + ".raw.jsonl")
    results, t0 = [], time.time()
    with modal.enable_output():
        with app.run():
            args = [(c, inst[c]["xy"], inst[c]["kind"], limits[c], perm) for c, perm in calls]
            for res in solve_coords.starmap(args, order_outputs=False, return_exceptions=True):
                if isinstance(res, Exception):
                    print("a call failed:", repr(res)[:300])
                    continue
                with raw.open("a", encoding="utf8") as fh:
                    fh.write(json.dumps(res) + "\n")
                for r in res:
                    results.append(r)
                    i = inst[r["name"]]
                    ok, length, why = tsplib.judge(r["tour"], i["xy"], i["kind"]) if r["tour"] else (False, -1, r["error"] or r["message"])
                    r.update(ok=ok, length=length if ok else None, why=why,
                             gap=round((length - i["optimum"]) / i["optimum"] * 100, 3) if ok else None)
                    print(f"[{time.time() - t0:6.0f} s] {r['name']:9} perm {r['perm']} limit {r['time_limit']:4} s: "
                          + (f"{length} gap {r['gap']:.2f}%" if ok else f"refused ({why})")
                          + f"  took {r['seconds']} s, matrix {r['matrix_seconds']} s, load {r['init_seconds']} s, "
                          + f"GPU {r['gpu_memory']}")
    rows = [{x: r.get(x) for x in ("name", "perm", "time_limit", "ok", "length", "gap", "why", "objective", "status",
                                   "message", "error", "seconds", "matrix_seconds", "init_seconds", "gpu", "gpu_memory",
                                   "matrix_as")} for r in results]
    Path(str(out) + ".json").write_text(json.dumps(rows, indent=1), encoding="utf8")
    lines = [f"{'instance':9} {'n':>6} {'optimum':>9} " + " ".join(f"{f'{f}: one':>14} {f'best of {a.perms}':>10}" for f in factors)]
    for name, i in inst.items():
        line = f"{name:9} {i['n']:6} {i['optimum']:9} "
        for lim in limits[name]:
            mine = [r for r in rows if r["name"] == name and r["time_limit"] == lim]
            one = [r["gap"] for r in mine if r["perm"] == 0 and r["ok"]]
            best = [r["gap"] for r in mine if r["ok"]]
            sec = [r["seconds"] for r in mine]
            cell = lambda g: f"{min(g):.2f}%" if g else "-"
            line += f"{f'{lim}s ' + cell(one):>14} {cell(best):>10} "
            line += f"({max(sec) if sec else 0:.0f}s) "
        lines.append(line)
    lines.append(f"\ngap to TSPLIB's optimum; one = numbering 0 alone, best = best of the {a.perms} numberings; "
                 f"in brackets the longest call at that limit; refused tours: {sum(not r['ok'] for r in rows)}")
    mism = [r for r in rows if r["ok"] and r["objective"] is not None and abs(r["objective"] - r["length"]) > 1e-6 * r["length"] + 1]
    lines.append(f"cuOpt's objective differs from the judged length in {len(mism)} of {sum(r['ok'] for r in rows)} tours")
    text = "\n".join(lines)
    Path(str(out) + ".txt").write_text(text + "\n", encoding="utf8")
    print("\n" + text)
    (out.parent / "DONE.txt").write_text(f"{out.name}: {len(rows)} results\n", encoding="utf8")


if __name__ == "__main__":
    main()
