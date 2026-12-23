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

OFFLINE_EXCLUDED = ("llm", "gpu", "quantum")
ARCHIVES = (
    "examples/computability/goldbach-governed-convolution/results/records.json.gz",
    "examples/computability/structural-memoization/results/records.json.gz",
    "examples/computability/factorization-patterns/results/records.json.gz",
)


def systems():
    out = []
    for f in sorted((ROOT / "examples").glob("**/system.json")):
        d = f.parent.relative_to(ROOT).as_posix()
        if any(x in d for x in OFFLINE_EXCLUDED):
            continue
        if d.startswith("examples/computability/") and "/native" in d:
            continue
        if d.startswith("examples/inheritance/"):
            continue
        out.append(d)
    return out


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
