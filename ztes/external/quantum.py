"""Adapter quantum: a small state-vector simulator (stochastic, or deterministic with a seed).

It stands in for a quantum processor in tests and examples, and says so in every answer. A circuit
of a few qubits is simulated exactly and measured `shots` times. Without a seed every call draws
fresh outcomes, as a processor would (stochastic); with a seed the outcomes are those of that seed
(deterministic). A back end on a real device (IonQ, IBM) is another adapter with the same input and
output.

Input:  {"qubits": n (1-16), "gates": [{"gate": g, "qubits": [...], "angle": "p/q"}, …],
         "shots": integer, "seed": integer (-1: none)}
         g is "h", "x", "z", "cx" (no angle), or a rotation by angle·π, the angle a rational as text:
         "rx" exp(-i angle·π/2 X), "rz" exp(-i angle·π/2 Z), and "rzn" exp(-i angle·π/2 Z⊗…⊗Z) on
         all its qubits (on a device: a ladder of CX, one RZ, the ladder reversed).
Output: {"counts": [{"bits": "q_{n-1} … q_0", "count": integer}, …]}, sorted by bits.

A batch, {"batch": [{"qubits", "gates"}, …], "shots", "seed", "options"}, runs every circuit with
the same shots (circuit i with seed + i) and answers {"results": [{"counts": …}, …]} in order; on a
device one job carries the whole batch, which costs far less than one job per circuit. The options
(error suppression on a device) are ignored by the simulator.
"""
import bisect
import math
import os
import random
from fractions import Fraction


def turns(text):
    """The angle "p/q" (in units of π) as a float of radians."""
    return float(Fraction(text)) * math.pi


def simulate(n, gates):
    amp = [0j] * (1 << n)
    amp[0] = 1 + 0j
    h = 1 / math.sqrt(2)
    for g in gates:
        name, q = g["gate"], g["qubits"]
        new = amp[:]
        if name == "h":
            b = 1 << q[0]
            for i in range(1 << n):
                if not i & b:
                    a0, a1 = amp[i], amp[i | b]
                    new[i], new[i | b] = h * (a0 + a1), h * (a0 - a1)
        elif name == "x":
            b = 1 << q[0]
            new = [amp[i ^ b] for i in range(1 << n)]
        elif name == "z":
            b = 1 << q[0]
            new = [-amp[i] if i & b else amp[i] for i in range(1 << n)]
        elif name == "cx":
            c, t = 1 << q[0], 1 << q[1]
            new = [amp[i ^ t] if i & c else amp[i] for i in range(1 << n)]
        elif name == "rx":
            b, th = 1 << q[0], turns(g["angle"]) / 2
            c, s = math.cos(th), -1j * math.sin(th)
            for i in range(1 << n):
                if not i & b:
                    a0, a1 = amp[i], amp[i | b]
                    new[i], new[i | b] = c * a0 + s * a1, s * a0 + c * a1
        elif name in ("rz", "rzn"):
            if name == "rz" and len(q) != 1:
                raise ValueError("rz acts on one qubit")
            mask, th = sum(1 << k for k in set(q)), turns(g["angle"]) / 2
            minus, plus = complex(math.cos(th), -math.sin(th)), complex(math.cos(th), math.sin(th))
            new = [amp[i] * (plus if bin(i & mask).count("1") % 2 else minus) for i in range(1 << n)]
        else:
            raise ValueError(f"unknown gate {name}")
        amp = new
    return [abs(a) ** 2 for a in amp]


class Adapter:
    VERSION = "3"
    EMPTY = {"counts": []}

    def describe(self):
        return {"service": "quantum", "version": self.VERSION, "behaviour": "stochastic",
                "input": {"record": {"qubits": "integer",
                                     "gates": {"list": {"record": {"gate": "text", "qubits": {"list": "integer"},
                                                                    "angle": "text"}}},
                                     "shots": "integer", "seed": "integer"}},
                "output": {"record": {"counts": {"list": {"record": {"bits": "text", "count": "integer"}}}}},
                "provenance": ["backend", "seed"], "empty": self.EMPTY,
                "note": "state-vector simulator; deterministic when a seed is given"}

    def invoke(self, x):
        if "batch" in x:
            seed = x.get("seed", -1)
            out = []
            for i, c in enumerate(x["batch"]):
                one = {"qubits": c.get("qubits", 1), "gates": c.get("gates", []), "shots": x.get("shots", 1),
                       "seed": seed + i if seed is not None and seed >= 0 else -1}
                r, behaviour, prov, error = self.invoke(one)
                if error:
                    return {"results": []}, behaviour, prov, f"circuit {i}: {error}"
                out.append(r)
            behaviour = "deterministic" if seed is not None and seed >= 0 else "stochastic"
            return {"results": out}, behaviour, dict(prov, circuits=len(out)), ""
        n, seed = x.get("qubits", 1), x.get("seed", -1)
        behaviour = "deterministic" if seed is not None and seed >= 0 else "stochastic"
        prov = {"backend": "state-vector simulator (software stand-in for a quantum processor)", "seed": seed}
        if not 1 <= n <= 16:
            return self.EMPTY, behaviour, prov, "qubits must be between 1 and 16"
        try:
            p = simulate(n, x.get("gates", []))
        except (ValueError, IndexError, KeyError, TypeError, ZeroDivisionError) as e:
            return self.EMPTY, behaviour, prov, f"{type(e).__name__}: {e}"[:300]
        rnd = random.Random(seed if behaviour == "deterministic" else int.from_bytes(os.urandom(8), "big"))
        cum, acc = [], 0.0
        for pi in p:
            acc += pi
            cum.append(acc)
        counts = {}
        for _ in range(x.get("shots", 1)):
            k = min(bisect.bisect_right(cum, rnd.random()), len(p) - 1)
            bits = format(k, f"0{n}b")
            counts[bits] = counts.get(bits, 0) + 1
        return {"counts": [{"bits": b, "count": c} for b, c in sorted(counts.items())]}, behaviour, prov, ""
