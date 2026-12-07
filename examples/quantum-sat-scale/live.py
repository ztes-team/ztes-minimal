"""Run quantum-sat-scale on the simulator or on an IBM Quantum processor, then show the record and replay it.

    python examples/quantum-sat-scale/live.py simulator --out runs/scale-sim
    python examples/quantum-sat-scale/live.py ibm --keys C:\\oee\\keys\\quantum.env --out runs/scale-ibm-1

Two jobs: the plain one (QAOA and the uniform control on four instances, 8 circuits) and the one
with error suppression (QAOA on the four instances, 4 circuits), each circuit measured 2,000 times.
Everything else (keys, budget of quantum seconds, replay without the processor) is that of
examples/quantum-sat/live.py, which this script calls; the default budget here is 60 quantum seconds.
"""
import importlib.util
import sys
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("quantum_sat_live", HERE.parent / "quantum-sat" / "live.py")
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)


def table(C, S):
    answers = {a["call"]: a for a in live.of(C, "sample")}
    inst = S["constants"]["INSTANCES"]
    print(f"\n{'call':>4}  {'job':12} {'n':>3} {'circuit':8} {'2q gates':>8} {'satisfying':>10} {'uniform':>8} "
          f"{'mean unsat':>10} {'uniform':>8}")
    for c in live.of(C, "check"):
        pv = answers[c["call"]]["provenance"]
        shape = pv.get("circuits") if isinstance(pv.get("circuits"), list) else [{}] * len(c["rows"])
        for r, sh in zip(c["rows"], shape):
            i = inst[r["instance"]]
            print(f"{c['call']:>4}  {c['job'][:12]:12} {r['n']:>3} {r['circuit']:8} "
                  f"{str(sh.get('two_qubit_gates', '')):>8} {r['satisfying']:>10} "
                  f"{r['shots'] * i['models'] / 2 ** r['n']:>8.1f} {float(Fraction(r['mean_unsat'])):>10.3f} "
                  f"{len(i['clauses']) / 8:>8.3f}")
        print(f"      back end {pv.get('backend')}, job {pv.get('job', '')}, quantum seconds {pv.get('quantum_seconds')}")
    print("models:", ", ".join(f"n = {m['n']} (call {m['call']})" for m in live.of(C, "model")) or "none")
    print("uniform: the satisfying shots and the mean number of unsatisfied clauses expected from uniform sampling")


if __name__ == "__main__":
    live.main(here=HERE, show=table, default_seconds=60.0)
