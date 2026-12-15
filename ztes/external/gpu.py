"""Adapter gpu: a routing solver on a GPU (NVIDIA cuOpt on a Modal T4), or a stand-in on the CPU (stochastic).

Input:  {"instance": {"D", "A", "B", "PAIRS"}, "time_limit": seconds, "perms": [0, 1, …]}
        One tour with time windows from city 0 and precedence pairs; one call of the solver per
        entry of perms, all at once in parallel containers (perm 0 keeps the numbering of the
        cities, any other perm numbers them anew, so that the calls search differently).
Output: {"results": [{"perm", "walk", "status", "objective", "seconds"}, …]} in the order of perms.

The back end is chosen by the environment of this process:
  ZTES_GPU=modal  cuOpt through Modal: the app is examples/gpu-tour/modal_app.py, or the file named
                  by ZTES_GPU_APP; MODAL_TOKEN_ID and MODAL_TOKEN_SECRET hold the credentials, which
                  never enter an input, an answer or the record.
  otherwise       the stand-in: exact enumeration on the CPU for at most 9 cities, labelled as a
                  stand-in in the provenance; enough to run and test the system without a GPU.
Whatever comes back is only a proposal: the criterion of the system judges every tour.
"""
import importlib.util
import itertools
import os
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _feasible_length(walk, D, A, B, PAIRS):
    """The length of a tour that keeps every window and pair, or None."""
    n = len(D)
    if sorted(walk) != list(range(n)) or walk[0] != 0:
        return None
    pos = {c: i for i, c in enumerate(walk)}
    if any(pos[p] > pos[q] for p, q in PAIRS):
        return None
    t, length = 0, 0
    for a, b in zip(walk, walk[1:] + [0]):
        t = max(t + D[a][b], A[b]) if b != 0 else t + D[a][b]
        length += D[a][b]
        if t > B[b]:
            return None
    return length


def stand_in(instance, perms):
    """Exact enumeration: the shortest feasible tour, the same for every perm (deterministic)."""
    D, A, B, P = instance["D"], instance["A"], instance["B"], instance.get("PAIRS", [])
    n = len(D)
    if n > 9:
        raise ValueError("the stand-in enumerates tours of at most 9 cities")
    best = None
    for rest in itertools.permutations(range(1, n)):
        walk = [0] + list(rest)
        length = _feasible_length(walk, D, A, B, P)
        if length is not None and (best is None or length < best[1]):
            best = (walk, length)
    return [{"perm": p, "walk": best[0] if best else [], "status": 0 if best else 3,
             "objective": best[1] if best else None, "seconds": 0.0} for p in perms]


class Adapter:
    VERSION = "1"
    EMPTY = {"results": []}

    def describe(self):
        return {"service": "gpu", "version": self.VERSION, "behaviour": "stochastic",
                "input": {"record": {"instance": "json", "time_limit": "integer", "perms": {"list": "integer"}}},
                "output": {"record": {"results": "json"}},
                "provenance": ["backend", "gpu", "seconds", "perms", "time_limit"],
                "empty": self.EMPTY,
                "note": "NVIDIA cuOpt on a Modal GPU (ZTES_GPU=modal), otherwise an exact stand-in for at most 9 cities"}

    def invoke(self, x):
        perms = list(x.get("perms", [0]))
        prov = {"backend": "", "perms": perms, "time_limit": x.get("time_limit", 5)}
        t0 = time.time()
        try:
            if os.environ.get("ZTES_GPU") != "modal":
                res = stand_in(x["instance"], perms)
                # not timed: the stand-in is deterministic, and a wall time in the record would make
                # two runs of the same system differ (seconds stays in the provenance, as 0.0)
                prov.update(backend="stand-in: exact enumeration on the CPU", gpu="", seconds=0.0)
                return {"results": res}, "stochastic", prov, ""
            if not os.environ.get("MODAL_TOKEN_ID") or not os.environ.get("MODAL_TOKEN_SECRET"):
                return self.EMPTY, "stochastic", prov, "MODAL_TOKEN_ID and MODAL_TOKEN_SECRET are not set"
            path = os.environ.get("ZTES_GPU_APP") or str(ROOT / "examples" / "gpu-tour" / "modal_app.py")
            import sys
            if str(Path(path).parent) not in sys.path:        # Modal imports the app by its module name
                sys.path.insert(0, str(Path(path).parent))
            mod = sys.modules.get("modal_app")
            if mod is None:
                spec = importlib.util.spec_from_file_location("modal_app", path)
                mod = importlib.util.module_from_spec(spec)
                sys.modules["modal_app"] = mod
                spec.loader.exec_module(mod)
            inst = {k: x["instance"][k] for k in ("D", "A", "B")}
            inst["PAIRS"] = x["instance"].get("PAIRS", [])
            with mod.app.run():
                out = list(mod.solve_many.starmap([([inst], prov["time_limit"], p) for p in perms]))
            res = [{"perm": p, "walk": o[0]["walk"], "status": o[0]["status"], "objective": o[0]["objective"],
                    "seconds": o[0]["seconds"]} for p, o in zip(perms, out)]
            prov.update(backend="NVIDIA cuOpt on Modal", gpu=out[0][0].get("gpu", "") if out else "",
                        seconds=round(time.time() - t0, 2))
            return {"results": res}, "stochastic", prov, ""
        except Exception as e:                                  # any failure is an error the criterion refuses
            return self.EMPTY, "stochastic", prov, f"{type(e).__name__}: {e}"[:300]
