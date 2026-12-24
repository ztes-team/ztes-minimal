"""The two studies of §6.9 of version 8 of the base paper: inheritance and synchronized passage.

The fast tests check the executed counterexample, the passage under a few schedules, and the stored
results; the slow ones compute both studies again and compare them with the stored results.
"""
import json
import random
import subprocess
import sys
import time

import pytest

from conftest import ROOT, quiet
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read
from ztes.system import workers
from ztes.system.system import System

sys.path.insert(0, str(ROOT / "experiments" / "inheritance"))
import corpus  # noqa: E402
import inherit  # noqa: E402


def test_an_omitted_reading_needs_the_skeleton():
    """Counterexample 6: the naive verifier accepts both inherited records, the skeleton tells them apart."""
    C = corpus.witness_example(["beta", "beta", "target"])
    Cp = corpus.witness_example(["beta", "gamma", "target"])
    assert verify(C) == [] and verify(Cp) == []
    S = [n for n in range(len(C)) if n != 8]
    assert [n for n in S if C[n] != Cp[n]] == [9]                 # only the hash link of target
    assert inherit.naive_verdict(C, S, 9)[0] and inherit.naive_verdict(Cp, S, 9)[0]
    assert not inherit.skeleton_verdict(C, S, 9)[0] and inherit.skeleton_verdict(Cp, S, 9)[0]
    assert 8 in inherit.witness(C, 9) and 8 not in inherit.witness(Cp, 9)


def test_a_witness_set_suffices_and_the_skeleton_regenerates_the_rest():
    """Lemma 8 and Corollary 11 on the payment example."""
    s, st = System(ROOT / "examples" / "payment"), MemoryStore()
    s.run(st, log=quiet)
    K = [dict(e) for e in read(st)]
    t = inherit.final_result(K)
    W = inherit.witness(K, t)
    assert inherit.skeleton_verdict(K, W, t)[0] and inherit.naive_verdict(K, W, t)[0]
    kind = inherit.kinds(K)
    evidence = [n for n in W if kind[n] in ("spec", "boundary", "genesis")]
    ok, v = inherit.skeleton_verdict(K, W, t, recompute=True, payload_positions=evidence)
    assert ok and v.recomputed and all(v.done[n]["payload"] == K[n]["payload"] for n in v.recomputed)


def passage_by_workers(name, seed):
    rnd = random.Random(seed)
    s, st = System(ROOT / "examples" / "passage" / name), MemoryStore()
    workers.run(s, st, log=quiet, hesitate=lambda: time.sleep(rnd.random() * 0.003), timeout=600.0)
    C = list(read(st))
    assert verify(C) == []
    pick = lambda a: [e["payload"] for e in C if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == a]
    return pick("merge"), pick("passage")


def test_a_rhythm_merge_gives_one_passage_under_every_schedule():
    """Theorem K with no merge input: the merge and the passage are the same by workers."""
    runs = [passage_by_workers("rhythm", seed) for seed in (1, 2, 3)]
    assert all(r == runs[0] for r in runs) and runs[0][1] == [{"round": 3, "at": []}]


def test_a_snapshot_passage_is_determined_by_its_merge_stream():
    """Corollary 10(a): equal merge streams give equal passages."""
    seen = {}
    for seed in (1, 2, 3, 4):
        merge, passage = passage_by_workers("snapshot", seed)
        key = json.dumps(merge, sort_keys=True)
        assert seen.setdefault(key, passage) == passage


def test_the_stored_results_confirm_every_hypothesis():
    inh = json.loads((ROOT / "experiments/inheritance/results/summary.json").read_text(encoding="utf-8"))
    assert all(inh[h] for h in ("H0", "H1", "H2", "H3_skeleton_refuses_all", "H4"))
    assert (inh["records"], inh["targets"], inh["H3_deletions"], inh["H3_naive_accepts"]) == (47, 114, 1612, 5)
    pas = json.loads((ROOT / "experiments/passage/results/summary.json").read_text(encoding="utf-8"))
    assert all(pas[h] for h in ("A0", "A1", "A2", "A4", "B1", "B2", "B3"))
    assert pas["A2_counts"] == [31, 9] and pas["A3_direct_passages_distinct"] == 16


@pytest.mark.slow
@pytest.mark.parametrize("script", ["experiments/inheritance/run.py", "experiments/inheritance/acceptances.py",
                                    "experiments/passage/run.py"])
def test_the_studies_compute_their_stored_results_again(script):
    r = subprocess.run([sys.executable, str(ROOT / script), "--check"], capture_output=True, text=True, timeout=3600)
    assert r.returncode == 0, r.stdout + r.stderr
