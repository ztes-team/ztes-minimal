"""Reproduce the counts and the version-sensitive controls of §8.7."""
import importlib.util
import json
from pathlib import Path

STUDY = Path(__file__).resolve().parents[1] / "experiments" / "inspection-evolution"
spec = importlib.util.spec_from_file_location("inspection_evolution", STUDY / "run.py")
experiment = importlib.util.module_from_spec(spec)
spec.loader.exec_module(experiment)


def test_revision_and_common_refinement():
    result = experiment.study()
    assert result == json.loads((STUDY / "results.json").read_text(encoding="utf8"))
    assert result["single_classes"] == [5, 5, 5]
    assert result["cumulative_classes"] == [5, 7, 8]
    assert result["report_words"] == 69
    assert result["outcomes"]["both"] == {"Not Yet": 7, "false": 32, "admitted": 30}
    for policy in ("left", "right"):
        assert result["outcomes"][policy] == {"Not Yet": 7, "false": 19, "admitted": 43}
    assert result["historical_control"] == {
        "cut": [1, 2], "grade": 2, "v2": True,
        "v3_on_original_inputs": False, "both_replay_modes_passed": True,
    }
    assert result["analogy"] == {"word": "LRRR", "positions": [7, 10], "B_image": [2, True]}
