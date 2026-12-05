"""Adapter emulator: deterministic functions in software (deterministic).

It stands in for a deterministic external service (an HTTP service, an FPGA) in tests and
examples, and is labelled as such in every answer's provenance. The same input gives the same
output on every machine, so re-execution reproduces it.

Input:  {"function": name, "args": {...}}
Functions:
  two_opt   args {"D": matrix, "walk": [0, …]} → {"walk": [...], "length": integer}: the closed
            tour improved by reversing segments (first improvement, scanned in a fixed order) until
            no reversal shortens it; D may be asymmetric.
"""


def tour_length(D, walk):
    return sum(D[walk[i]][walk[(i + 1) % len(walk)]] for i in range(len(walk)))


def two_opt(D, walk):
    best, L = list(walk), tour_length(D, walk)
    improved = True
    while improved:
        improved = False
        for i in range(1, len(best) - 1):
            for j in range(i + 1, len(best)):
                cand = best[:i] + best[i:j + 1][::-1] + best[j + 1:]
                c = tour_length(D, cand)
                if c < L:
                    best, L, improved = cand, c, True
                    break
            if improved:
                break
    return {"walk": best, "length": L}


FUNCTIONS = {"two_opt": two_opt}


class Adapter:
    VERSION = "1"
    EMPTY = {}

    def describe(self):
        return {"service": "emulator", "version": self.VERSION, "behaviour": "deterministic",
                "input": {"record": {"function": "text", "args": "any"}}, "output": "any",
                "provenance": ["emulates"], "empty": self.EMPTY, "functions": sorted(FUNCTIONS),
                "note": "deterministic functions in software, standing in for an HTTP service or an FPGA"}

    def invoke(self, x):
        f = FUNCTIONS.get(x.get("function"))
        prov = {"emulates": "a deterministic external service (software stand-in)"}
        if f is None:
            return self.EMPTY, "deterministic", prov, f"no function {x.get('function')!r}"
        try:
            return f(**x.get("args", {})), "deterministic", prov, ""
        except Exception as e:
            return self.EMPTY, "deterministic", prov, f"{type(e).__name__}: {e}"[:300]
