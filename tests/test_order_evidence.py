"""The order-evidence study (experiments/order-evidence, X4): confirmations of order for one admission.

The fast tests execute a few orders of examples/payment and examples/passage/snapshot and check the
stored results; the slow one computes the study again and compares it with the stored results.
"""
import json
import subprocess
import sys

import pytest

from conftest import ROOT

import importlib.util  # noqa: E402

# Loaded by path under its own name: other tests import modules called run (experiments/run.py).
_spec = importlib.util.spec_from_file_location("order_evidence_run", ROOT / "experiments" / "order-evidence" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

RESULTS = ROOT / "experiments" / "order-evidence" / "results"


def test_the_second_transfer_is_admitted_exactly_when_the_override_precedes_it():
    """P2, P3 on two orders that differ only in the side of O."""
    before = run.payment_run(("R1", "F1", "R2", "F2", "O", "T", "D", "R3", "F3"))
    after = run.payment_run(("R1", "F1", "R2", "F2", "T", "D", "O", "R3", "F3"))
    for r in (before, after):
        assert r["surrounding_admitted"] and r["R2"] and r["J_from_record"] == r["J_from_order"]
    assert (before["admitted"], before["events"]) == (True, 18)
    assert (after["admitted"], after["events"]) == (False, 17)
    assert before["streams"] == after["streams"] and before["candidate"] == after["candidate"]


def test_the_middle_position_needs_three_confirmations_and_the_rule_makes_the_first_proof_dear():
    """P5 and S3 from the stored intersections."""
    p = json.loads((RESULTS / "payment.json").read_text(encoding="utf-8"))["intersections"]
    assert [p[c]["b"] for c in ("L+", "M+", "H+")] == [2, 3, 2]
    assert all(p[c]["Q_proofs"] == [["O"]] and p[c]["K_min"] == p[c]["b"] for c in p)
    s = json.loads((RESULTS / "scheduling-rule.json").read_text(encoding="utf-8"))["intersections"]["M+"]
    assert (s["a"], s["b"], s["d"], s["K_min"], s["K_max"]) == (1, 2, 2, 3, 3)
    assert s["B_proofs"] == [["R3", "F3"]]


def test_the_passage_has_one_outcome_and_a_history_for_each_placement():
    """N1-N4 on two placements, after M3 and after M7: the same outcome, different merge prefixes."""
    order, _ = run.reference_order()
    merges = [i for i, a in enumerate(order) if a == "merge"]
    seen = []
    for i in (merges[2], merges[6]):
        C, at_d, _ = run.execute(run.SNAPSHOT, order[:i + 1] + [None] + order[i + 1:], "passage")
        merge_before = sum(1 for n, (a, _) in run.occurrences(C).items() if n < at_d["n"] and a == "merge")
        seen.append((at_d["result"], json.dumps(at_d["candidate"], sort_keys=True), merge_before))
        assert run.verify(C) == []
    assert seen[0][:2] == seen[1][:2] and json.loads(seen[0][1])["round"] == 3
    assert (seen[0][2], seen[1][2]) == (3, 7)


def test_the_stored_results():
    """Every registered prediction holds in results/summary.json."""
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    assert set(summary) == {"P1", "P2", "P3", "P4", "P5", "P6", "S1", "S2", "S3", "F1", "F2", "F3",
                            "N1", "N2", "N3", "N4"}
    assert all(summary.values())


@pytest.mark.slow
def test_the_study_computes_its_stored_results_again():
    r = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "experiments" / "order-evidence" / "run.py"), "--check"],
                       capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "results agree" in r.stdout
