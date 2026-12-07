"""Adapter ibm: the circuits of the adapter quantum, run on an IBM Quantum processor (stochastic).

Same input and output as `quantum` (a list of gates on n qubits, measured `shots` times; the seed is
ignored, since a processor has none). The circuit is built in Qiskit (`circuit`), transpiled for the
back end and run once by the Sampler primitive of Qiskit Runtime, in job mode (the Open Plan has no
sessions).

Credentials come from the environment of this process and never enter an input, an answer or the
record: IBM_QUANTUM_TOKEN (the API key) and IBM_QUANTUM_INSTANCE (the CRN of the instance). The back
end is IBM_QUANTUM_BACKEND, or the least busy operational one. The provenance holds the back end, the
job id, the shots, the depth and two-qubit gate count after transpilation, and the quantum seconds
the provider reports for the job, so that a criterion or a KPI can account for every second used.

A batch (see the adapter quantum) is one job with one circuit per PUB, every PUB with the same
shots; its options may switch on error suppression for the whole job: {"dd": true} dynamical
decoupling (XY4), {"twirling": true} Pauli twirling of the gates and of the measurements. The
answer is {"results": [{"counts": …}, …]} in order, and the provenance lists per circuit the depth
and two-qubit gates after transpilation.

Requires `qiskit` and `qiskit-ibm-runtime`; they are imported only when this adapter is called.
"""
import math
import os
from fractions import Fraction


def circuit(n, gates):
    """The Qiskit circuit of a gate list of the adapter quantum, with every qubit measured.
    rzn on qubits q0 … qk is a ladder of CX into qk, RZ on qk, and the ladder reversed."""
    from qiskit import QuantumCircuit
    qc = QuantumCircuit(n)
    for g in gates:
        name, q = g["gate"], g["qubits"]
        if name == "h":
            qc.h(q[0])
        elif name == "x":
            qc.x(q[0])
        elif name == "z":
            qc.z(q[0])
        elif name == "cx":
            qc.cx(q[0], q[1])
        elif name == "rx":
            qc.rx(float(Fraction(g["angle"])) * math.pi, q[0])
        elif name in ("rz", "rzn"):
            qs = sorted(set(q))
            for a, b in zip(qs, qs[1:]):
                qc.cx(a, b)
            qc.rz(float(Fraction(g["angle"])) * math.pi, qs[-1])
            for a, b in reversed(list(zip(qs, qs[1:]))):
                qc.cx(a, b)
        else:
            raise ValueError(f"unknown gate {name}")
    qc.measure_all()
    return qc


def seconds(job):
    """The quantum seconds the provider reports for a finished job, or None if it reports none yet."""
    for read in (lambda: job.usage(),
                 lambda: job.metrics().get("usage", {}).get("quantum_seconds"),
                 lambda: job.metrics().get("usage", {}).get("seconds")):
        try:
            v = read()
        except Exception:                                        # the counts stand without the metrics
            continue
        if isinstance(v, (int, float)) and v > 0:
            return v
    return None


class Adapter:
    VERSION = "2"
    EMPTY = {"counts": []}

    def describe(self):
        return {"service": "ibm", "version": self.VERSION, "behaviour": "stochastic",
                "input": "the input of the adapter quantum (the seed is ignored)",
                "output": {"record": {"counts": {"list": {"record": {"bits": "text", "count": "integer"}}}}},
                "provenance": ["backend", "job", "shots", "depth", "two_qubit_gates", "quantum_seconds"],
                "empty": self.EMPTY,
                "note": "an IBM Quantum processor through Qiskit Runtime (Sampler, job mode)"}

    def invoke(self, x):
        prov = {"backend": "", "job": "", "shots": x.get("shots", 0)}
        token, instance = os.environ.get("IBM_QUANTUM_TOKEN"), os.environ.get("IBM_QUANTUM_INSTANCE")
        if not token or not instance:
            return self.EMPTY, "stochastic", prov, "IBM_QUANTUM_TOKEN and IBM_QUANTUM_INSTANCE are not set"
        try:
            from qiskit.transpiler import generate_preset_pass_manager
            from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2
            service = QiskitRuntimeService(channel="ibm_quantum_platform", token=token, instance=instance)
            name = os.environ.get("IBM_QUANTUM_BACKEND")
            backend = service.backend(name) if name else service.least_busy(operational=True, simulator=False)
            pm = generate_preset_pass_manager(backend=backend, optimization_level=2)
            batch = x["batch"] if "batch" in x else [x]
            isas = [pm.run(circuit(c.get("qubits", 1), c.get("gates", []))) for c in batch]
            shape = []
            for isa in isas:
                ops = isa.count_ops()
                shape.append({"depth": isa.depth(),
                              "two_qubit_gates": sum(ops.get(g, 0) for g in ("cx", "cz", "ecr", "rzz"))})
            prov["backend"] = backend.name
            if "batch" in x:
                prov["circuits"] = shape
            else:
                prov.update(shape[0])
            sampler = SamplerV2(mode=backend)
            opts = x.get("options", {}) or {}
            if opts.get("dd"):
                sampler.options.dynamical_decoupling.enable = True
                sampler.options.dynamical_decoupling.sequence_type = "XY4"
            if opts.get("twirling"):
                sampler.options.twirling.enable_gates = True
                sampler.options.twirling.enable_measure = True
            prov["options"] = opts
            job = sampler.run(isas, shots=x.get("shots", 1))
            prov["job"] = job.job_id()
            res = job.result()
            outs = []
            for i in range(len(isas)):
                counts = res[i].data.meas.get_counts()
                outs.append({"counts": [{"bits": b, "count": c} for b, c in sorted(counts.items())]})
            prov["quantum_seconds"] = seconds(job)
            return ({"results": outs} if "batch" in x else outs[0]), "stochastic", prov, ""
        except Exception as e:                                   # any failure is an error the criterion refuses
            return self.EMPTY, "stochastic", prov, f"{type(e).__name__}: {e}"[:300]
