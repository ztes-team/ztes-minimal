"""Step 0 of gpu-tour: cuOpt on a Modal T4, on the twenty instances of the series of llm-repair
(OEE Heuristic Agents), judged here against the windows and the pairs and compared with the optima
that HiGHS proved and with the local search of ZTES alone.

    python examples/gpu-tour/probe.py --keys C:\\oee\\keys\\modal.env --series <dir of series-n30> --time-limit 10

The keys file holds MODAL_TOKEN_ID and MODAL_TOKEN_SECRET; they go into the environment of this
process only. One call carries all twenty instances, so the container starts once.
"""
import argparse
import glob
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "llm-tour"))


def keys(path):
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--series", required=True, help="directory of the series-n30 instances")
    p.add_argument("--time-limit", type=int, default=10)
    p.add_argument("--out", default="gpu-probe.json")
    a = p.parse_args()
    k = keys(a.keys)
    for n in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        if not k.get(n):
            sys.exit(f"{n} is not in {a.keys}")
        os.environ[n] = k[n]
    files = sorted(glob.glob(os.path.join(a.series, "n30-s*.json")))
    inst = [json.load(open(f, encoding="utf8")) for f in files]
    import modal
    from lib import evaluate                      # the criterion of llm-tour: feasibility and length
    from modal_app import app, solve_many
    print(f"{len(inst)} instances, time limit {a.time_limit} s each, one call")
    with modal.enable_output():
        with app.run():
            res = solve_many.remote([{x: i[x] for x in ("D", "A", "B", "PAIRS")} for i in inst], a.time_limit)
    Path(a.out + ".raw").write_text(json.dumps(res), encoding="utf8")       # kept before anything is printed
    rows = []
    print(f"\n{'instance':12} {'pairs':5} {'s':>6} {'cuOpt':>7} {'judged':>22} {'optimum':>7} {'ZTES':>6} {'gap':>7}")
    for f, i, r in zip(files, inst, res):
        v = evaluate(r["walk"], i["D"], i["A"], i["B"], i["PAIRS"]) if r["walk"] else [False, -1, r.get("error") or "no tour"]
        gap = (v[1] - i["reference"]["length"]) / i["reference"]["length"] * 100 if v[0] else None
        rows.append({"instance": Path(f).stem, **r, "feasible": v[0], "length": v[1], "reason": v[2],
                     "optimum": i["reference"]["length"], "ztes_local": i.get("ztes_local"), "gap_percent": gap})
        print(f"{Path(f).stem:12} {str(r['pairs']):5} {r['seconds']:>6} {str(r['objective']):>7} "
              f"{(str(v[1]) if v[0] else v[2][:22]):>22} {i['reference']['length']:>7} {str(i.get('ztes_local')):>6} "
              f"{(f'{gap:.2f}%' if gap is not None else '-'):>7}")
    for r in rows[:2]:
        print(r["instance"], "modes tried:", r.get("tried"))
    ok = [r for r in rows if r["feasible"]]
    print(f"\nfeasible {len(ok)} of {len(rows)}; at the optimum {sum(r['length'] == r['optimum'] for r in ok)}; "
          f"GPU {res[0].get('gpu') if res else '?'}")
    Path(a.out).write_text(json.dumps(rows, indent=1), encoding="utf8")
    print("written", a.out)


if __name__ == "__main__":
    main()
