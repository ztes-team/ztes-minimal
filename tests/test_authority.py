"""The study of the authority over a criterion (experiments/authority, X18).

The fast tests check the stored results, one script of each variant against the oracle, and that
the systems on disk are those the driver writes; the slow one computes the study again and compares
it with the stored results.
"""
import importlib.util
import json
import os
import subprocess
import sys

import pytest

from conftest import ROOT

# Loaded by path under its own name: other tests import modules called run (experiments/run.py).
_spec = importlib.util.spec_from_file_location("authority_run", ROOT / "experiments" / "authority" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

STUDY = ROOT / "experiments" / "authority"


def test_every_registered_prediction_holds_in_the_stored_results():
    s = json.loads((STUDY / "results" / "summary.json").read_text(encoding="utf-8"))
    assert len(s["predictions"]) == 5 and all(s["predictions"].values())
    assert s["violating"] == run.PREDICTED_COUNTS
    assert s["scripts"] == {"A": 2800, "not-a1": 399, "not-a2": 399, "not-a3": 399, "not-a4": 399, "not-a5": 399}
    assert s["workers"] == {"identical": 56, "scripts": 56}


@pytest.mark.parametrize("variant, word", sorted(run.SHOWCASE.items()))
def test_one_script_of_each_variant_agrees_with_the_oracle(variant, word):
    """The script that shows what the variant changes: ZTES and the oracle decide every item alike."""
    x = run.measure(word, variant)
    assert x["decisions"] == x["oracle"] and x["replays"]
    assert run.violates(x) == (variant != "A")


def test_a_forged_approval_differs_from_a_true_one_only_by_its_lineage():
    """Under the five conditions the forged approval f and the approval v have the same content: f is
    refused and v carries the change, because provenance is the coordinate of the event."""
    assert run.CONTENT["f"] == run.CONTENT["v"]
    x = run.measure("fv", "A")
    assert x["decisions"] == [["refuse", run.NOT_AUTHORISED], ["govern", None]]


def test_the_systems_on_disk_are_those_the_driver_writes(tmp_path):
    run.write_systems(tmp_path)
    on_disk = STUDY / "systems"

    def files(d):
        return {p.relative_to(d).as_posix(): p.read_bytes() for p in d.rglob("*") if p.is_file()
                and "__pycache__" not in p.parts}

    assert sorted(p.name for p in on_disk.iterdir() if p.is_dir()) == sorted(f"{v}-{w}" for v, w in run.SHOWCASE.items())
    # Git can check out all fixtures as LF or CRLF. Adapt only the generated
    # bytes to that one convention. Mixed endings in a fixture still fail.
    sample = next(on_disk.glob("*/system.json")).read_bytes()
    eol = b"\r\n" if sample.endswith(b"\r\n") else b"\n"
    for v, w in run.SHOWCASE.items():
        generated = files(tmp_path / f"{v}-{w}")
        expected = {name: data.replace(os.linesep.encode("ascii"), eol) for name, data in generated.items()}
        assert files(on_disk / f"{v}-{w}") == expected


@pytest.mark.slow
def test_the_study_computes_its_stored_results_again():
    r = subprocess.run([sys.executable, str(STUDY / "run.py"), "--check"], capture_output=True, text=True, timeout=3600)
    assert r.returncode == 0 and "results agree" in r.stdout, r.stdout + r.stderr
