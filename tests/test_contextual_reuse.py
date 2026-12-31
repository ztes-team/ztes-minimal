"""The contextual-reuse supplement regenerates its own data from repository systems."""
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
STUDY = ROOT / "experiments" / "contextual-reuse"


def test_contextual_reuse_report(tmp_path):
    result = tmp_path / "report.json"
    args = ["--inspection"]
    subprocess.run([sys.executable, str(STUDY / "run.py"), "--out", str(result), *args],
                   cwd=ROOT, env=dict(os.environ, PYTHONUTF8="1"), check=True)
    report = json.loads(result.read_text(encoding="utf-8"))
    extra = report["inspection"]
    assert extra["trials"] == 207 and extra["joint_classes"] == [5, 7, 8]
    assert extra["rules_2_3_classes"] == 8
    assert extra["after_appending_R_to_LR_and_LLLR"] == [2, 1]
    assert extra["historical"]["both_replay_modes_passed"]
    assert report == json.loads((STUDY / "results.json").read_text(encoding="utf-8"))
    cells = report["plans"]["cells"]
    assert [cells[k]["ontology"] + cells[k]["criterion"]
            for k in ("baseline", "prune", "reuse", "both")] == [1640, 144, 828, 80]
    saved = report["plans"]["omitted"]
    assert saved["pruning"] + saved["memoization"] - saved["intersection"] == 782


def _repeat(script, fixture, tmp_path):
    target = tmp_path / fixture
    subprocess.run([sys.executable, str(STUDY / script), "--out", str(target)],
                   cwd=ROOT, env=dict(os.environ, PYTHONUTF8="1"), check=True)
    actual = json.loads(target.read_text(encoding="utf-8"))
    assert actual == json.loads((STUDY / fixture).read_text(encoding="utf-8"))
    return actual


def test_local_equations(tmp_path):
    result = _repeat("local_equations.py", "local_equations.json", tmp_path)
    assert set(result["only_one_equation_fails"]) == {"A", "B", "Z"}
    counts = result["counts"]
    assert counts["all_pairs"] == 648 * 72
    assert counts["locally_certified"] == 648 * 6
    assert counts["uncertified_equal_terminal"] == 11664


def test_key_record_and_payment(tmp_path):
    result = _repeat("paired_check.py", "verification.json", tmp_path)
    assert result["remark_A"]["factorable"] == 462
    assert result["fixed_prefix"]["ordered_pairs"] == 36
    paired = result["payment"]
    assert paired["full_prefixes_equal"] and paired["both_replays_pass"]
    assert paired["predicate_calls"] == {"direct": 11, "indexed": 3}
    assert paired["bad_verdict_cache_steps"] == [9, 15]
