"""The lineage study (experiments/lineage, X3): a lineage of holders passes a record on over a lossy channel.

The fast tests check the chain of ten generations, one lineage of it against the verifiers, and the
stored results; the slow one computes the study again and compares it with the stored results.
"""
import json
import subprocess
import sys

import pytest

from conftest import ROOT

import importlib.util  # noqa: E402

# Loaded by path under its own name: other tests import modules called run (experiments/run.py).
_spec = importlib.util.spec_from_file_location("lineage_run", ROOT / "experiments" / "lineage" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

RESULTS = ROOT / "experiments" / "lineage" / "results"


def test_the_grounds_of_the_newest_rule_reach_back_to_the_first_one():
    """L5: the witness sets of the governing events of the chain grow and contain one another."""
    K = run.chain_record()
    rec = run.Rec("lineage/chain", K)
    steward = [n for n, e in enumerate(K) if "carries" in e["coord"]]
    Ws = [set(rec.witness(s)) for s in steward]
    assert len(steward) == run.G
    assert all(Ws[i] < Ws[i + 1] for i in range(run.G - 1))


def test_one_lineage_of_the_chain_agrees_with_the_verifiers():
    """L0 on one lineage of Part B: the oracle and ZTES give the same verdict at every holder."""
    K = run.chain_record()
    rec = run.Rec("lineage/chain", K)
    steward = [n for n, e in enumerate(K) if "carries" in e["coord"]]
    gen = {p: next(i for i, s in enumerate(steward, 1) if p <= s) for p in range(len(K))}
    W = set(rec.witness(steward[-1]))
    U = set(rec.evidence(sorted(W)))
    for policy in ("P1", "P2", "P3_2"):
        for g, surv, held, _ in run.one_lineage(rec, list(range(len(K))), gen, policy, 0.05, f"test|{policy}", U):
            end = steward[g - 1]
            Wg = set(rec.witness(end))
            got = run.ztes_verdict(K[:end + 1], policy, {p for p in surv if p <= end}, {p for p in held if p <= end}, end)
            assert got == (Wg <= held)


def test_the_stored_results():
    s = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    assert s["L0"]["holds"] and s["L0"]["cases"] == 2140 and s["L0"]["disagree_P1_P3"] == 0
    assert s["L3"]["holds"] and s["L5"]["holds"] and s["L2"]["P2_at_least_P1"]
    assert s["L4"]["skeleton_accepts_insufficient"] == 0
    # the registered checks of L1 and L2 that fail are cells whose prediction is below 1/N (README)
    forms = json.loads((RESULTS / "forms.json").read_text(encoding="utf-8"))
    failing = [f for f in forms if not f["holds"]]
    assert all(f["part"] == "B" and f["predicted"] < 1 / run.N for f in failing) and len(failing) == 4
    assert all(f["holds"] for f in forms if f["part"] == "A")


@pytest.mark.slow
@pytest.mark.parametrize("script", ["experiments/lineage/run.py", "experiments/lineage/exact.py"])
def test_the_study_computes_its_stored_results_again(script):
    r = subprocess.run([sys.executable, str(ROOT / script), "--check"], capture_output=True, text=True, timeout=3600)
    assert r.returncode == 0, r.stdout + r.stderr
