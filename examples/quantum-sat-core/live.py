"""Run quantum-sat-core on the simulator or on an IBM Quantum processor, then show the record and replay it.

    python examples/quantum-sat-core/live.py simulator --out runs/core-sim
    python examples/quantum-sat-core/live.py ibm --keys C:\\oee\\keys\\quantum.env --out runs/core-ibm-1
    python examples/quantum-sat-core/live.py ibm --keys … --out … --instance 1 --stalls 8

One job per stall (QAOA on the core and the uniform control, 256 shots each). --instance chooses
another random 3-CNF of 60 variables and 252 clauses (generate.py; the seed of the walk follows it),
--stalls how many stalls may call the service. Keys, the budget of quantum seconds (default 90 here)
and replay without the processor are those of examples/quantum-sat/live.py, which this script calls.
"""
import importlib.util
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("quantum_sat_live", HERE.parent / "quantum-sat" / "live.py")
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)
spec = importlib.util.spec_from_file_location("quantum_sat_core_generate", HERE / "generate.py")
generate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(generate)


def configure(p):
    p.add_argument("--instance", type=int, help="seed of another instance of 60 variables and 252 clauses")
    p.add_argument("--stalls", type=int, help="how many stalls may call the service")
    p.add_argument("--arm", choices=["qaoa", "uniform", "exact", "none"], help="whose proposal is applied")


def tweak(S, a):
    K = S["constants"]
    if a.instance:
        K["CLAUSES"] = generate.instance(a.instance, K["N"], len(K["CLAUSES"]))
        K["SEED"] = a.instance
    if a.stalls:
        K["STALLS"] = a.stalls
    if a.arm:
        K["ARM"] = a.arm


def table(C, S):
    answers = {x["call"]: x for x in live.of(C, "sample")}
    resolves = {r["stall"]: r for r in live.of(C, "resolve")}
    print(f"\n{'stall':>5} {'segment':>7} {'unsat':>5} {'2q gates':>8} {'QAOA':>5} {'uniform':>7} {'exact':>5}  "
          f"{'applied':8} learned")
    for s, c in zip(live.of(C, "stall"), live.of(C, "check")):
        pv = answers[s["stall"] + 1]["provenance"]
        g = pv["circuits"][0].get("two_qubit_gates", "") if isinstance(pv.get("circuits"), list) else ""
        r = resolves.get(s["stall"], {})
        print(f"{s['stall']:>5} {s['segment']:>7} {s['unsat']:>5} {str(g):>8} {c['qaoa'][1]:>5} {c['uniform'][1]:>7} "
              f"{r.get('exact_unsat', ''):>5}  {str(r.get('applied', '')):8} {len(r.get('learned', []))} literals")
    walks = live.of(C, "walk")
    last = walks[-1] if walks else {}
    print(f"walk: {len(walks)} segments, {'solved' if last.get('unsat') == 0 else str(last.get('unsat')) + ' unsatisfied at the end'}")
    print("QAOA, uniform, exact: the fewest clauses of the whole formula left unsatisfied by the best sample of each")


if __name__ == "__main__":
    live.main(here=HERE, show=table, default_seconds=90.0, configure=configure, tweak=tweak)
