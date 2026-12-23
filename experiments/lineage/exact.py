"""Exact binomial tails for the checks of L1-L3 (forms.json), looked at after the run.

The registered checks compare a share with its prediction by a normal approximation (4 standard
errors). Where the prediction is below 1/N, one surviving lineage out of N already exceeds 4 standard
errors, so the approximation does not apply. This script gives, for every check of one target (Part
B), the exact two-sided binomial probability of a deviation at least as large as the one observed,
and the number of checks under 0.01.

    python experiments/lineage/exact.py            # writes results/exact.json
    python experiments/lineage/exact.py --check    # compares with it

This analysis was not registered; it explains the checks of L1 and L2 that fail.
"""
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
N = 1000


def pmf(n, p):
    return [math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]


def two_sided(k, n, p):
    """Probability of an outcome no more likely than k (the exact two-sided binomial test)."""
    if p in (0.0, 1.0):
        return 1.0 if k == round(n * p) else 0.0
    f = pmf(n, p)
    return min(1.0, sum(x for x in f if x <= f[k] * (1 + 1e-9)))


def analyse():
    forms = json.loads((HERE / "results" / "forms.json").read_text(encoding="utf-8"))
    rows = []
    for f in forms:
        if f["targets"] != 1:
            continue
        k = round(f["observed"] * N)
        rows.append({k2: f[k2] for k2 in ("part", "policy", "lambda", "g", "target", "observed", "predicted", "holds")}
                    | {"p_exact": round(two_sided(k, N, f["predicted"]), 6)})
    failing = [r for r in rows if not r["holds"]]
    return {"checks": len(rows), "p_below_0.01": sum(r["p_exact"] < 0.01 for r in rows),
            "failing_registered_checks": failing, "rows": rows}


def main():
    res = analyse()
    path = HERE / "results" / "exact.json"
    text = json.dumps(res, indent=1, ensure_ascii=False, sort_keys=True) + "\n"
    if "--check" in sys.argv:
        same = path.read_text(encoding="utf-8") == text
        print("exact tails agree" if same else "exact tails differ")
        sys.exit(0 if same else 1)
    path.write_text(text, encoding="utf-8")
    print(f"{res['checks']} checks of one target; exact two-sided p < 0.01 in {res['p_below_0.01']}")
    for r in res["failing_registered_checks"]:
        print(f"  {r['policy']} λ={r['lambda']} g={r['g']} {r['target']}: {r['observed']} against "
              f"{r['predicted']}, exact p = {r['p_exact']}")


if __name__ == "__main__":
    main()
