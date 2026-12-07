"""quantum-sat (examples/quantum-sat): the circuit encodes the clauses, the simulator's rotations are
the ones a device runs, and the adapter ibm refuses to run without credentials."""
import json
from fractions import Fraction
from pathlib import Path

import pytest

from ztes.external import ibm, quantum
from ztes.model.language import SAFE, library

HERE = Path(__file__).parent.parent / "examples" / "quantum-sat"
LIB = library((HERE / "lib.py").read_text(encoding="utf8"), SAFE)
K = json.loads((HERE / "system.json").read_text(encoding="utf8"))["constants"]
N, CLAUSES = K["N"], K["CLAUSES"]


def bits(a):
    return format(a, f"0{N}b")


def test_the_phase_terms_are_the_number_of_unsatisfied_clauses():
    terms = LIB["phase_terms"](CLAUSES)
    for a in range(2 ** N):
        z = [1 - 2 * ((a >> q) & 1) for q in range(N)]           # Z eigenvalue of qubit q
        cost = Fraction(len(CLAUSES), 8)                        # the constant of every product
        for qs, w in terms:
            p = 1
            for q in qs:
                p *= z[q]
            cost += Fraction(w, 8) * p
        assert cost == LIB["unsat_count"](bits(a), CLAUSES, N)


def test_the_instance_has_two_models_and_qaoa_samples_them_more_often_than_chance():
    models = [a for a in range(2 ** N) if LIB["unsat_count"](bits(a), CLAUSES, N) == 0]
    assert len(models) == 2
    for plan, low, high in ((K["PLAN"][0], 0.02, 0.03), (K["PLAN"][1], 2 / 1024 - 1e-12, 2 / 1024 + 1e-12)):
        p = quantum.simulate(N, LIB["circuit"](N, CLAUSES, plan["layers"]))
        assert low <= sum(p[a] for a in models) <= high


def test_the_rotations_of_the_simulator():
    one = quantum.simulate(1, [{"gate": "rx", "qubits": [0], "angle": "1"}])       # exp(-iπ/2 X) = -iX
    assert one[1] == pytest.approx(1)
    plus = [{"gate": "h", "qubits": [0]}, {"gate": "h", "qubits": [1]}]
    zz = quantum.simulate(2, plus + [{"gate": "rzn", "qubits": [0, 1], "angle": "1"},
                                     {"gate": "h", "qubits": [0]}, {"gate": "h", "qubits": [1]}])
    assert zz[3] == pytest.approx(1)                           # exp(-iπ/2 ZZ) |++> = -i|-->


def test_the_simulator_agrees_with_the_circuit_a_device_runs():
    pytest.importorskip("qiskit")
    from qiskit.quantum_info import Statevector
    gates = LIB["circuit"](N, CLAUSES, K["PLAN"][0]["layers"])
    qc = ibm.circuit(N, gates)
    qc.remove_final_measurements()
    assert max(abs(a - b) for a, b in zip(quantum.simulate(N, gates), Statevector(qc).probabilities())) < 1e-9


def test_ibm_without_credentials_is_an_error(monkeypatch):
    monkeypatch.delenv("IBM_QUANTUM_TOKEN", raising=False)
    out, behaviour, _, error = ibm.Adapter().invoke({"qubits": 1, "gates": [], "shots": 1})
    assert out == {"counts": []} and behaviour == "stochastic" and "IBM_QUANTUM_TOKEN" in error


def test_the_record_of_the_ibm_run_replays_without_the_processor():
    import gzip
    from ztes.substrate.replay import verify
    with gzip.open(HERE / "results" / "ibm-1.records.json.gz", "rt", encoding="utf8") as f:
        C = json.load(f)
    assert verify(C) == []
    checks = [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == "check"]
    assert [(c["satisfying"], c["mean_unsat"]) for c in checks] == [(12, "468/125"), (1, "5123/1000")]


def test_a_batch_is_the_circuits_one_by_one():
    q = quantum.Adapter()
    a = {"qubits": 2, "gates": [{"gate": "h", "qubits": [0]}, {"gate": "cx", "qubits": [0, 1]}]}
    b = {"qubits": 1, "gates": [{"gate": "rx", "qubits": [0], "angle": "1/3"}]}
    out, behaviour, prov, error = q.invoke({"batch": [a, b], "shots": 50, "seed": 4, "options": {"dd": True}})
    assert error == "" and behaviour == "deterministic" and prov["circuits"] == 2
    assert out["results"] == [q.invoke(dict(a, shots=50, seed=4))[0], q.invoke(dict(b, shots=50, seed=5))[0]]


def test_the_scale_instances_have_few_models_and_qaoa_beats_chance_on_each():
    S = json.loads((HERE.parent / "quantum-sat-scale" / "system.json").read_text(encoding="utf8"))["constants"]
    lib = library((HERE.parent / "quantum-sat-scale" / "lib.py").read_text(encoding="utf8"), SAFE)
    for inst in S["INSTANCES"][:2]:                     # 10 and 12 variables: enumeration is quick
        n, cl = inst["n"], inst["clauses"]
        models = [a for a in range(2 ** n) if lib["unsat_count"](format(a, f"0{n}b"), cl, n) == 0]
        assert len(models) == inst["models"]
        p = quantum.simulate(n, lib["circuit"](n, cl, inst["layers"]))
        assert sum(p[a] for a in models) > 10 * len(models) / 2 ** n


def test_the_record_of_the_scale_run_replays_without_the_processor():
    import gzip
    from ztes.substrate.replay import verify
    with gzip.open(HERE.parent / "quantum-sat-scale" / "results" / "ibm-1.records.json.gz", "rt", encoding="utf8") as f:
        C = json.load(f)
    assert verify(C) == []
    models = [e["payload"]["n"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == "model"]
    assert models == [10, 12, 14, 16]
