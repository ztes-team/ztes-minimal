"""The records of the inheritance study (DESIGN.md, §3), in a fixed order.

Systems are executed under the agenda on a record kept in memory; the archived records of
examples/computability are read as they are stored.
"""
import gzip
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.system.system import System  # noqa: E402

ARCHIVES = (
    "examples/computability/goldbach-governed-convolution/results/records.json.gz",
    "examples/computability/structural-memoization/results/records.json.gz",
    "examples/computability/factorization-patterns/results/records.json.gz",
)


# The 26 systems registered in DESIGN.md (every system of examples/ that ran offline on 23 December
# 2026, without the native folders of examples/computability). Fixed, so that later examples do not
# change the corpus.
SYSTEMS = (
    "examples/aco",
    "examples/aco-draw",
    "examples/agent",
    "examples/computability/halting/antihydra",
    "examples/computability/halting/collatz",
    "examples/computability/halting/finish-fair",
    "examples/computability/halting/finish-unfair",
    "examples/computability/halting/finish-unreachable",
    "examples/computability/halting/machines",
    "examples/computability/structural-memoization/thread/governed",
    "examples/computability/structural-memoization/thread/regions",
    "examples/computability/structural-memoization/thread/scaling",
    "examples/computability/structural-memoization/thread/scaling-pruned",
    "examples/dedekind-cut",
    "examples/factorization",
    "examples/payment",
    "examples/physics/absorbing-walk/bright",
    "examples/physics/absorbing-walk/dark",
    "examples/physics/absorbing-walk/dephasing",
    "examples/physics/path-sums/barrier",
    "examples/physics/path-sums/checkerboard",
    "examples/physics/path-sums/two-slits",
    "examples/prime-witnesses",
    "examples/sqrt2",
    "examples/tsp",
    "examples/tsp-bnb",
)


def systems():
    return list(SYSTEMS)


def run_system(d):
    s, st = System(str(ROOT / d)), MemoryStore()
    s.run(st, log=lambda *a: None)
    return [dict(e) for e in read(st)]


def records():
    """[(name, events)] in a fixed order: the systems, then the archived records."""
    out = [(d.removeprefix("examples/"), run_system(d)) for d in systems()]
    for a in ARCHIVES:
        model = a.split("/")[2]
        for name, K in json.load(gzip.open(ROOT / a)).items():
            out.append((f"archive/{model}/{name}", K))
    return out


def witness_example(order):
    """A record of examples/inheritance/witness with phase 3 invoked in the given order."""
    s, st = System(str(ROOT / "examples/inheritance/witness")), MemoryStore()
    z0 = s.run(st, log=lambda *a: None, plan=[{"phase": 1}, {"phase": 2}])
    for a in order:
        r, _ = z0.execute(a)
        if r != "admitted":
            raise RuntimeError(f"{a}: {r}")
    return [dict(e) for e in read(st)]
