"""The studies of §5.7 and of Corollary 12: records kept in copies (experiments/delay, X32) and replay
from separate logs (experiments/separate-logs, X33).

The fast tests check the stored results, a few runs over copies and every schedule of the small systems;
the slow ones compute the studies again and compare them with the stored results.
"""
import importlib.util
import json
import subprocess
import sys

import pytest

from conftest import ROOT, quiet
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read
from ztes.system.report import check_expect
from ztes.system.system import System


def load(folder, name):
    """A driver loaded by path under its own name: other tests import modules called run."""
    s = importlib.util.spec_from_file_location(name, ROOT / "experiments" / folder / "run.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


x32, x33 = load("delay", "delay_run"), load("separate-logs", "logs_run")


def stored(folder, name):
    return json.loads((ROOT / "experiments" / folder / "results" / name).read_text(encoding="utf-8"))


@pytest.mark.parametrize("folder, n", [("delay", 10), ("separate-logs", 5)])
def test_every_registered_prediction_holds_in_the_stored_results(folder, n):
    s = stored(folder, "summary.json")
    assert set(s) - {"counts"} == {f"P{i}" for i in range(1, n + 1)}
    assert all(v for k, v in s.items() if k != "counts")


@pytest.mark.parametrize("path", ["examples/factorization", "examples/payment", "examples/passage/rhythm", "experiments/e2-end/iteration"])
def test_a_delay_changes_no_determinate_stream(path):
    """Theorem W: copies without a shared store hold the streams of one record, also with two workers and crashes."""
    ref = x32.agenda(path)
    for workers in (1, 2):
        r = x32.one_run(path, (), workers, 11, ref)
        assert r["copies agree"] and r["as the agenda"] and r["two contents"] == 0
        assert not r["copies that fail the full replay"] and r["events that fail on their reads"] == 0


def test_a_judgment_of_the_latest_state_replays_on_its_reads_and_not_on_every_copy():
    """Proposition 20: an event that names its reads replays on every copy; one that reads the latest state only on its reads."""
    latest = [x32.one_run("examples/passage/snapshot", ("merge",), 1, s, None) for s in (1, 2, 3)]
    named = [x32.one_run("experiments/delay/systems/snapshot-named", ("merge",), 1, s, None) for s in (1, 2, 3)]
    assert all(r["events that fail on their reads"] == 0 for r in latest + named)
    assert any(r["copies with a judgment that fails"] for r in latest) and not any(r["copies with a judgment that fails"] for r in named)


def test_the_rule_of_an_account_is_specified_and_not_given():
    """Two correct withdrawals can break the rule of an account; an account, a rule over claims or a compensation keeps it."""
    paid = lambda f: [w for w in "pq" if f["payloads"].get(w)]
    open_ = x32.small("withdrawal-open")
    assert open_["sequences"] == 6 and sum(f["sequences"] for f in open_["final sets"] if len(paid(f)) == 2) == 4
    assert all(f["valid"] == f["orders"] for f in open_["final sets"])
    assert all(paid(f) == [f["payloads"]["account"][0]["who"]] for f in x32.small("withdrawal-account")["final sets"])
    assert [paid(f) for f in x32.small("withdrawal-agreement")["final sets"]] == [["p"]]
    assert all((len(paid(f)) == 2) == ("refund" in f["payloads"]) for f in x32.small("withdrawal-compensation")["final sets"])


def test_a_change_of_versions_belongs_to_the_stream_it_governs():
    """Counterexample 7, and its repair by condition (W3)."""
    foreign, own = x32.small("change-foreign")["final sets"], x32.small("change-own")["final sets"]
    assert any(f["valid"] == 0 and not f["acyclic"] for f in foreign)
    assert all(f["valid"] == f["orders"] > 0 for f in own)
    assert all(f["valid are the linear extensions of →"] for f in foreign + own)          # Lemma 12


def test_a_worker_is_replaced_without_agreement():
    """Corollary 13: a successor writes a stream of its own, and a compensation corrects a conflict; (W2): one name, one writer."""
    r = x32.small("withdrawal-successor")
    assert r["sequences with two contents"] == 0 and all(f["valid"] == f["orders"] > 0 for f in r["final sets"])
    ends = [([w for w in "pq" if f["payloads"].get(w)], [x["of"] for x in f["payloads"].get("refund", [])], f["payloads"]["account_1"][0]["who"])
            for f in r["final sets"]]
    assert any(len(paid) == 2 for paid, _, _ in ends)
    assert all(back == ([w for w in "pq" if w != first] if len(paid) == 2 else []) for paid, back, first in ends)
    assert x32.two_accounts()["two contents at"] == ["account"]
    assert x32.small("withdrawal-agreement", workers=2)["sequences with two contents"] == 0


def test_an_admission_replays_from_separate_logs():
    """Corollary 12 on one record, and the counts of comparisons of §4.2.7 and §4.3.4."""
    s, st = System(ROOT / "examples" / "agent"), MemoryStore()
    s.run(st, log=quiet)
    rows = x33.study_record("agent", [dict(e) for e in read(st)])
    assert rows and all(r["events"] == r["version recovered"] == r["true in every order"] and r["most per stream"] <= 2 for r in rows)
    c = {r["place"]["consent"]: r for r in x33.part_c()["consent"]}
    assert (c[2]["a"], c[2]["b"], [x["still needed"] for x in c[2]["certificates"]]) == (1, 1, [1, 0])


def test_the_small_systems_run_as_they_say():
    for d in sorted((ROOT / "experiments").glob("*/systems/*/system.json")):
        if d.parts[-4] in ("delay", "separate-logs"):
            s, st = System(d.parent), MemoryStore()
            s.run(st, log=quiet)
            assert s.check(log=quiet) == [] and verify(read(st)) == [] and check_expect(s, read(st), log=quiet) == [], d


@pytest.mark.slow
@pytest.mark.parametrize("folder", ["delay", "separate-logs"])
def test_the_studies_compute_their_stored_results_again(folder):
    r = subprocess.run([sys.executable, str(ROOT / "experiments" / folder / "run.py"), "--check"], capture_output=True, text=True)
    assert r.returncode == 0 and "results agree" in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]
