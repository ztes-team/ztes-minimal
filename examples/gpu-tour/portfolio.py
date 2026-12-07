"""How much time cuOpt needs, and what a few parallel calls give: short time limits, and a portfolio of
the same instances with their cities numbered anew, each call in its own container, all at once.

    python examples/gpu-tour/portfolio.py --keys C:\\oee\\keys\\modal.env --data C:\\oee\\tsptw

Instances: the ten of 200 customers and n150w60 (Dumas), n100w120 and n100w160 (Gendreau), 25 in
all, among them the five whose tour stayed above the best-known value in the earlier runs. For every
time limit (1, 2, 5, 10 s) and every numbering (0 is the original, 1 to 5 shuffled) one call solves
all of them; every tour is judged again; each call also reports the seconds to load cuOpt and, per
instance, cuOpt's curve of the best objective every 0.5 s. Reported per instance and limit: the
original numbering alone, and the best of the six (the portfolio).
"""
import argparse
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "llm-tour"))
sys.path.insert(0, str(HERE))

MISSED = ["n100w160.005", "n100w160.002", "n100w120.001", "n200w40.001", "n150w60.005"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--limits", default="1,2,5,10")
    p.add_argument("--perms", type=int, default=6)
    p.add_argument("--out", default="gpu-portfolio.json")
    a = p.parse_args()
    import bench
    inst = [i for i in bench.load(Path(a.data), ("n100", "n150", "n200"))
            if i["name"] in MISSED or i["name"].startswith(("n200", "n150w60"))
            or (i["set"].startswith("Gendreau") and i["name"].startswith(("n100w120", "n100w160")))]
    seen, chosen = set(), []
    for i in inst:                                       # one copy of each name (both sets may hold it)
        if (i["set"], i["name"]) not in seen:
            seen.add((i["set"], i["name"]))
            chosen.append(i)
    inst = chosen
    k = bench.keys(a.keys)
    for n in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[n] = k[n]
    limits = [int(x) for x in a.limits.split(",")]
    configs = [(lim, perm) for lim in limits for perm in range(a.perms)]
    print(f"{len(inst)} instances, {len(configs)} calls in parallel (limits {limits}, {a.perms} numberings)")
    import modal
    from lib import evaluate
    from modal_app import app, solve_many
    payload = [{x: i[x] for x in ("D", "A", "B", "PAIRS")} for i in inst]
    with modal.enable_output():
        with app.run():
            results = list(solve_many.starmap([(payload, lim, perm) for lim, perm in configs]))
    Path(a.out + ".raw").write_text(json.dumps({"configs": configs, "results": results}), encoding="utf8")
    rows = []
    for (lim, perm), res in zip(configs, results):
        for i, r in zip(inst, res):
            v = evaluate(r["walk"], i["D"], i["A"], i["B"], []) if r["walk"] else [False, -1, "no tour"]
            rows.append({"set": i["set"], "instance": i["name"], "limit": lim, "perm": perm, "feasible": v[0],
                         "length": v[1] if v[0] else None, "best": i["best"], "seconds": r["seconds"],
                         "curve": r.get("curve", ""), "init_seconds": r.get("init_seconds")})
    Path(a.out).write_text(json.dumps(rows, indent=1), encoding="utf8")
    print(f"\n{'instance':14} {'best':>7} " + " ".join(f"{f'{l}s one':>9} {f'{l}s six':>9}" for l in limits))
    for i in inst:
        line = f"{i['name']:14} {str(i['best']):>7} "
        for lim in limits:
            mine = [r for r in rows if r["instance"] == i["name"] and r["set"] == i["set"] and r["limit"] == lim]
            one = [r["length"] for r in mine if r["perm"] == 0 and r["feasible"]]
            six = [r["length"] for r in mine if r["feasible"]]
            fmt = lambda x: "-" if not x else (f"{(min(x) - i['best']) / i['best'] * 100:.2f}%" if i["best"] else str(min(x)))
            line += f"{fmt(one):>9} {fmt(six):>9} "
        print(line)
    print("\ngap to the best known: one = original numbering only, six = best of the six numberings; written", a.out)


if __name__ == "__main__":
    main()
