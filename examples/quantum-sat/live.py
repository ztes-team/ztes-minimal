"""Run quantum-sat on the simulator or on an IBM Quantum processor, then show the record and replay it.

    python examples/quantum-sat/live.py simulator --out runs/qsat-sim
    python examples/quantum-sat/live.py ibm --keys C:\\oee\\keys\\quantum.env --out runs/qsat-ibm-1
    python examples/quantum-sat/live.py ibm --keys … --out … --calls 1      # the QAOA circuit only

A keys file has lines NAME=VALUE: IBM_QUANTUM_TOKEN=… (the API key) and IBM_QUANTUM_INSTANCE=… (the
CRN of an Open Plan instance), optionally IBM_QUANTUM_BACKEND=… . They are put in the environment of
this process only, never printed, and never part of the record (the adapter ibm records the back
end, the job id and the quantum seconds the provider reports).

What the script does:
  1. copies the system into --out/system, with the service of `sample` set to the one chosen and
     CALLS to --calls, and runs it (the record is in --out/record);
  2. stops calling the processor once the quantum seconds reported in this run reach --max-seconds
     (an answer past the budget is an error, which the criterion refuses: no event); a job whose
     seconds the provider does not report counts as --assume-seconds (5 by default; IBM shows about
     0.03 RU, under 2 s, for a small single-circuit job);
  3. prints every call: the circuit, the back end, the job, the quantum seconds, how many of the shots
     satisfy every clause, the mean number of unsatisfied clauses, and the model if one was found;
  4. replays the record (R2) with the credentials removed: the processor is not called.

Requires `qiskit` and `qiskit-ibm-runtime` for the service ibm (pip install qiskit qiskit-ibm-runtime).
"""
import argparse
import json
import os
import shutil
import sys
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
HERE = Path(__file__).resolve().parent      # another example may pass its own (quantum-sat-scale)
SECRETS = ("IBM_QUANTUM_TOKEN", "IBM_QUANTUM_INSTANCE")


def keys(path):
    """NAME=VALUE lines of a keys file (blank lines and # comments skipped)."""
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def of(C, a):
    return [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a]


def table(C, N):
    answers, checks, models = {a["call"]: a for a in of(C, "sample")}, of(C, "check"), of(C, "model")
    print(f"\n{'call':>4}  {'circuit':26} {'back end':14} {'q-sec':>6} {'shots':>6} {'satisfying':>10} "
          f"{'mean unsat':>10}  best")
    for c in checks:
        pv = answers[c["call"]]["provenance"]
        sec = pv.get("quantum_seconds")
        print(f"{c['call']:>4}  {c['circuit'][:26]:26} {str(pv.get('backend', ''))[:14]:14} "
              f"{'' if sec is None else sec:>6} {c['shots']:>6} {c['satisfying']:>10} "
              f"{float(Fraction(c['mean_unsat'])):>10.3f}  {c['best_bits']} ({c['best_unsat']} unsatisfied)")
        if pv.get("job"):
            print(f"      job {pv['job']}, depth {pv.get('depth')}, two-qubit gates {pv.get('two_qubit_gates')}")
    print(f"uniform sampling would satisfy every clause in 2 of {2 ** N} assignments "
          f"({2 / 2 ** N:.4f} of the shots), with 21/4 = 5.25 clauses unsatisfied on average")
    print("model:", models[0]["assignment"] if models else "none sampled")


def main(here=None, show=None, default_seconds=6.0, configure=None, tweak=None):
    here = here or HERE
    show = show or (lambda C, S: table(C, S["constants"]["N"]))
    p = argparse.ArgumentParser()
    p.add_argument("service", choices=["simulator", "ibm"])
    p.add_argument("--keys", help="keys file (needed for ibm)")
    p.add_argument("--out", required=True, help="directory for the system copy and the record (must not exist)")
    p.add_argument("--calls", type=int, choices=[1, 2], default=2, help="how many calls (jobs) of the plan")
    p.add_argument("--assume-seconds", type=float, default=5.0,
                   help="quantum seconds counted for a job whose seconds the provider does not report")
    p.add_argument("--backend", help="an IBM back end by name (default: the least busy one)")
    p.add_argument("--max-seconds", type=float, default=default_seconds, help="quantum seconds this run may use")
    if configure:
        configure(p)
    a = p.parse_args()

    from ztes.substrate.replay import verify
    from ztes.substrate.store import DiskStore, read
    from ztes.system.system import System

    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists: choose a new directory for a new record")
    if a.service == "ibm":
        if not a.keys:
            sys.exit("--keys is needed for ibm")
        k = keys(a.keys)
        missing = [n for n in SECRETS if not k.get(n)]
        if missing:
            sys.exit(f"{', '.join(missing)} not in {a.keys}")
        os.environ.update({n: v for n, v in k.items() if n.startswith("IBM_QUANTUM_")})
        if a.backend:
            os.environ["IBM_QUANTUM_BACKEND"] = a.backend

    system = out / "system"
    shutil.copytree(here, system, ignore=shutil.ignore_patterns("__pycache__", "live.py", "results", "*.md"))
    (system / "DESIGN.md").write_text(f"A copy of examples/{here.name} made by live.py; see the original.\n")
    onto = system / "abstractions" / "sample" / "ontology.v1.json"
    spec = json.loads(onto.read_text(encoding="utf8"))
    spec["external"]["service"] = "quantum" if a.service == "simulator" else "ibm"
    onto.write_text(json.dumps(spec, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    sj = system / "system.json"
    S = json.loads(sj.read_text(encoding="utf8"))
    if "CALLS" in S["constants"]:
        S["constants"]["CALLS"] = a.calls
    if tweak:
        tweak(S, a)
    S.pop("expect", None)
    sj.write_text(json.dumps(S, indent=2, ensure_ascii=False) + "\n", encoding="utf8")

    from ztes.external import ibm
    used = [0.0]
    call = ibm.Adapter.invoke
    def budgeted(self, x):                                 # no new job once the budget is spent
        if used[0] >= a.max_seconds:
            return self.EMPTY, "stochastic", {}, f"budget of {a.max_seconds} quantum seconds spent"
        r = call(self, x)
        sec = r[2].get("quantum_seconds")
        if sec is None and not r[3]:                       # not reported: counted as --assume-seconds
            sec = a.assume_seconds
            print("the provider reported no quantum seconds for this job; counted as", sec)
        used[0] += sec or 0
        if r[3]:
            print("the service said:", r[3])
        return r
    ibm.Adapter.invoke = budgeted

    print(f"1. run with {a.service}, at most {S['constants'].get('CALLS', S['constants'].get('STALLS'))} call(s); record in {out / 'record'}")
    System(system).run(DiskStore(out / "record"), log=lambda *x: None)
    C = list(read(DiskStore(out / "record")))
    show(C, S)
    print(f"quantum seconds reported in this run: {used[0]:g} (budget {a.max_seconds:g})")
    if a.service == "ibm":
        text = "".join(f.read_bytes().decode("latin1") for f in (out / "record").rglob("*") if f.is_file())
        assert not any(os.environ[n] in text for n in SECRETS), "a credential is in the record"
        for n in SECRETS:
            os.environ.pop(n)
    problems = verify(C)
    print(f"\n2. replay (R2) of {len(C)} events without the service:", problems or "OK")
    (out / "DONE.txt").write_text(f"{len(C)} events, replay {'OK' if not problems else problems}\n", encoding="utf8")


if __name__ == "__main__":
    main()
