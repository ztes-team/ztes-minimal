"""The study of the spectral reading of a pattern (experiments/spectral, X22).

The fast tests check the stored results, the transform against the direct sums, the counted
operations and one record of each variant of X18; the slow one computes the study again and compares
it with the stored results.
"""
import importlib.util
import json
import random
import subprocess
import sys

import pytest

from conftest import ROOT

# Loaded by path under its own name: other tests import modules called run (experiments/run.py).
_spec = importlib.util.spec_from_file_location("spectral_run", ROOT / "experiments" / "spectral" / "run.py")
run = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run)

STUDY = ROOT / "experiments" / "spectral"


def stored(name):
    return json.loads((STUDY / "results" / name).read_text(encoding="utf-8"))


def test_every_registered_prediction_holds_in_the_stored_results():
    s = stored("summary.json")
    assert len(s["predictions"]) == 4 and all(s["predictions"].values())
    assert s["filters_fire"] == {"A": 0, "not-a1": 0, "not-a2": 122, "not-a3": 141, "not-a4": 18, "not-a5": 326}
    assert s["violating"] == {"A": 0, **run.x18.PREDICTED_COUNTS}
    assert s["invisible_under_not_a1"] == 122
    assert s["attempts"]["A"] == {"T1": 1534, "T2": 1534, "T3": 1534}
    assert s["records_same_as_x18"] == 4795 and s["positions"]["most"] <= 8


def test_the_transform_agrees_with_the_direct_sums():
    """Over Z_257 with length 16 the transform is exact for sequences of length up to 8: the inverse
    undoes it, and every correlation and convolution equals the direct one."""
    assert pow(run.OMEGA, run.LENGTH, run.P) == 1 and pow(run.OMEGA, run.LENGTH // 2, run.P) == run.P - 1
    rnd = random.Random(22)
    for _ in range(300):
        n = rnd.randint(1, 8)
        x, y = ([rnd.randint(0, 1) for _ in range(n)] for _ in range(2))
        assert run.ntt(run.ntt(run.padded(x)), invert=True) == run.padded(x)
        assert run.correlate(x, y) == run.correlate_direct(x, y)
        assert run.convolve(x, y) == run.convolve_direct(x, y)
        assert run.dc(x) == sum(x)


def test_the_counted_operations_of_one_convolution():
    """Change 1: one convolution of length 16 takes the registered count plus N for the scaling."""
    ops = [0]
    run.convolve([1] * 8, [1] * 8, ops=ops)
    c = run.cost(8)
    assert ops[0] == c["transform_with_scaling"] == c["transform"] + c["N"] == 128
    assert stored("summary.json")["cost"] == run.cost_table()


@pytest.mark.parametrize("variant, word", sorted(run.x18.SHOWCASE.items()))
def test_one_record_of_each_variant_is_read_as_stored(variant, word):
    """The script that shows each variant of X18: its reading is the stored one, the spectral clauses
    agree with the certificate, and a filter fires exactly when an attack succeeded (not under not-a1)."""
    decisions = json.loads((ROOT / "experiments" / "authority" / "results" / "decisions.json").read_text(encoding="utf-8"))
    m = run.measure(word, variant, decisions[variant][word])
    table = stored("readings.json")
    assert [int(m["reading"][c]) for c in table["columns"]] == table["readings"][variant][word]
    assert m["exact"] and m["same_as_x18"]
    assert (m["reading"]["L3-I1"], m["reading"]["L3-I2"], m["reading"]["L3-S2"]) == (m["i1"], m["i2"], m["s2"])
    assert run.fires(m) == (variant not in ("A", "not-a1"))
    assert m["violates"] == (variant != "A")


@pytest.mark.slow
def test_the_study_computes_its_stored_results_again():
    r = subprocess.run([sys.executable, str(STUDY / "run.py"), "--check"], capture_output=True, text=True, timeout=3600)
    assert r.returncode == 0 and "results agree" in r.stdout, r.stdout + r.stderr
