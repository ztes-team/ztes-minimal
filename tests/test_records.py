"""The record of every example under the agenda, pinned by a digest.

A change of the substrate that keeps its semantics, such as an optimization, must leave every
record identical: every coordinate, every payload, every hash link, in the same order. The digests
were taken at commit 822d15c. A change that alters a record on purpose (a new field of a coordinate,
a changed example) updates the digest here and says why in its commit message.
"""
import hashlib
import json

import pytest

from conftest import EXAMPLES, ROOT, quiet
from ztes.substrate.store import MemoryStore, read
from ztes.system.system import System

PINNED = {                      # example: (events, digest of the record)
    "aco":             (73,  "449255bb3c29dce2"),
    "aco-draw":        (138, "de75462c47bef7af"),
    "agent":           (85,  "275977ab65c077bd"),   # added in 0.1.1
    "computability/factorization-patterns/native":            (15, "d185eea265dd5ec7"),   # added in 0.1.3
    "computability/halting/antihydra":             (1012, "91db8f046e3e1a14"),   # added in 0.1.3
    "computability/halting/collatz":               (1009, "0c534871d6cb5392"),   # added in 0.1.3
    "computability/halting/finish-fair":           (26,   "1768734bf6acabc2"),   # added in 0.1.3
    "computability/halting/finish-unfair":         (50,   "2f1ca06deb972113"),   # added in 0.1.3
    "computability/halting/finish-unreachable":    (50,   "bbcf4291e6688799"),   # added in 0.1.3
    "computability/halting/machines":              (183,  "b34659e7f8958d8b"),   # added in 0.1.3
    "computability/goldbach-governed-convolution/native":  (17,   "52b5fc3c8031881e"),   # added in 0.1.3
    "computability/structural-memoization/native/governance": (23, "b87ed66c8af6807d"),
    "computability/structural-memoization/native/reuse":      (21, "d5671f0f2120839b"),
    "computability/structural-memoization/thread/governed":       (118, "2815939ce84aa8db"),   # added in 0.1.3
    "computability/structural-memoization/thread/regions":        (70,  "810568ff4fd36f9e"),   # added in 0.1.3
    "computability/structural-memoization/thread/scaling":        (89,  "3c1e3192eec355c5"),   # added in 0.1.3
    "computability/structural-memoization/thread/scaling-pruned": (89,  "b5bf4d7115548bc2"),   # added in 0.1.3
    "dedekind-cut":    (26,  "cb2a10ba074ba456"),
    "factorization":   (27,  "7412db70b15c9f13"),
    "inheritance/witness": (11, "c494e482ba4489f4"),   # added in 0.1.5: Counterexample 6 of §6.9
    "lineage/chain":       (49, "f59e05c2fa9a9818"),   # added in 0.1.6: the ten generations of the lineage study
    "passage/direct":      (60, "1b0609afb0e5f18b"),   # added in 0.1.5: the passage read without a merge
    "passage/rhythm":      (74, "b440f417782787b2"),   # added in 0.1.5: a merge with a common rhythm
    "passage/snapshot":    (74, "9e2e3888e73b714b"),   # added in 0.1.5: a merge of the latest reports
    "llm-organize":    (48,  "3a6440767830f447"),   # added after 0.1.3: a language model as three abstractions of ZTES (the stand-in of conftest)
    "llm-tour":        (24,  "a0df31ed9534532c"),   # added after 0.1.3: a language model as an external service (the stand-in of conftest)
    "llm-assist":      (29,  "bcfccd2c474f832f"),   # added after 0.1.3: ZTES organizes, a language model where it is stuck (the stand-in of conftest)
    "payment":         (21,  "93eab31cd4750c1f"),
    "physics/absorbing-walk/bright":    (52,  "eb2877635c0da683"),   # added in 0.1.3
    "physics/absorbing-walk/dark":      (53,  "0ebb500a5a75349b"),   # added in 0.1.3
    "physics/absorbing-walk/dephasing": (76,  "c65b4d6f0416b80d"),   # added in 0.1.3
    "physics/path-sums/barrier":      (237, "697c69821b4e496d"),   # added in 0.1.3
    "physics/path-sums/checkerboard": (50,  "ea260db8d38fef00"),   # added in 0.1.3
    "physics/path-sums/two-slits":    (89,  "3f029aeb116dc81a"),   # added in 0.1.3
    "prime-witnesses": (26,  "912bd79788754d47"),
    "quantum-sat":     (15,  "e3fb001adc730912"),   # added after 0.1.3: a quantum service (the seeded simulator) samples a 3-CNF
    "gpu-tour":          (13, "fb626f5da7b5e8e2"),   # added after 0.1.3: a GPU routing solver as an external service, the CPU stand-in (untimed since 15 Dec 2026)
    "quantum-sat-core":  (37, "94df45e8a7927f80"),   # added after 0.1.3: a located call at each stall of WalkSAT, the seeded simulator
    "quantum-sat-scale": (18, "6804e3c2173742e4"),   # added after 0.1.3: four instances of 10 to 16 variables, two batches of the seeded simulator
    "inspection":     (14,  "d4a862b6fdc67ffb"),   # added in 0.1.7: two inspection reports and one release (§8.7)
    "sqrt2":           (16,  "2ac1e04d3a666ca2"),
    "tsp":             (468, "2f197520f400df1c"),
    "tsp-bnb":         (71,  "0ac6d3fa72f98c17"),
}


def digest(C):
    """The first 16 hexadecimal digits of SHA-256 over the canonical JSON of the whole record."""
    text = json.dumps(C, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def test_every_example_is_pinned():
    assert sorted(PINNED) == EXAMPLES


@pytest.mark.parametrize("name", sorted(PINNED))
def test_the_record_is_the_pinned_one(name):
    system, store = System(ROOT / "examples" / name), MemoryStore()
    system.run(store, log=quiet)
    C = list(read(store))
    assert (len(C), digest(C)) == PINNED[name]
