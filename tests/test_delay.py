"""The studies of §5.7 and of Corollary 12: records kept in copies (experiments/delay, X32) and replay
from separate logs (experiments/separate-logs, X33).

The fast tests check the stored results, a few runs over copies and every schedule of the small systems;
the slow ones compute the studies again and compare them with the stored results.
"""
import gzip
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
    """Naming the cut for the criterion can preserve judgment replay while full replay still fails."""
    latest = [x32.one_run("examples/passage/snapshot", ("merge",), 1, s, None) for s in (1, 2, 3)]
    named = [x32.one_run("experiments/delay/systems/snapshot-named", ("merge",), 1, s, None) for s in (1, 2, 3)]
    assert all(r["events that fail on their reads"] == 0 for r in latest + named)
    assert all(r["copies with a judgment that fails"] for r in latest)
    assert all(not r["copies with a judgment that fails"] and r["copies that fail the full replay"] for r in named)


def test_workers_of_a_determinate_lineage_write_the_same_record():
    """Corollary 15: no insert is conditional between the workers, and no address receives two records."""
    archived = stored("delay", "copies.json")
    determinate = [r for system in archived.values() if system["group"] == "determinate" for r in system["runs"]]
    assert sum(r["workers"] == 2 for r in determinate) == 160
    assert not any(r["two contents"] for r in determinate)
    assert x32.small("withdrawal-agreement", workers=2)["sequences with two contents"] == 0
    assert x32.two_accounts()["two contents at"] == ["account"]          # (W2): this lineage is not determinate


def test_x32_replay_modes_on_receiving_copies():
    archived = stored("delay", "copies.json")
    def failures(rows):
        return (len(rows), sum(bool(r["copies with a judgment that fails"]) for r in rows),
                sum(bool(r["copies that fail the full replay"]) for r in rows))

    assert failures(archived["examples/passage/snapshot"]["runs"]) == (40, 40, 40)
    assert failures(archived["experiments/delay/systems/snapshot-named"]["runs"]) == (40, 0, 40)
    assert failures(archived["examples/prime-witnesses"]["runs"]) == (40, 0, 32)
    assert failures(archived["examples/passage/direct"]["runs"]) == (40, 29, 29)
    determinate = [r for system in archived.values() if system["group"] == "determinate" for r in system["runs"]]
    assert failures(determinate) == (323, 0, 0)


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
    # Two accounts can name the same request. Only two distinct payments trigger a refund.
    choices = [(f["payloads"]["account_1"][0]["who"], f["payloads"].get("account_2", [{}])[0].get("who"))
               for f in r["final sets"]]
    assert len(choices) == 34
    assert sum(a == b for a, b in choices) == 15
    assert sum(b is not None and a != b for a, b in choices) == 16
    assert all((len(paid) == 2) == (b is not None and a != b) for (a, b), (paid, _, _) in zip(choices, ends))
    assert all(back == ([w for w in "pq" if w != first] if len(paid) == 2 else []) for paid, back, first in ends)
    assert x32.two_accounts()["two contents at"] == ["account"]
    assert x32.small("withdrawal-agreement", workers=2)["sequences with two contents"] == 0


def test_an_admission_replays_from_separate_logs():
    """Corollary 12 on one record, and the counts of comparisons of §4.2.7 and §4.3.4."""
    s, st = System(ROOT / "examples" / "agent"), MemoryStore()
    s.run(st, log=quiet)
    rows = x33.study_record("agent", [dict(e) for e in read(st)])
    assert rows and all(r["events"] == r["version recovered"] == r["true in every order"] and r["most per stream"] <= 2 for r in rows)
    panels = x33.part_c()
    c = {r["place"]["consent"]: r for r in panels["consent"]}
    assert (c[2]["a"], c[2]["b"], [x["still needed"] for x in c[2]["certificates"]]) == (1, 1, [1, 0])
    for name, change in (("terms-governed", "governor"), ("terms-data", "terms")):
        after = next(r for r in panels[name] if r["place"][change] == 1)
        assert (after["a"], after["b"]) == (3, 4)
        assert after["certificates"] == [{"comparisons": ["party_1 1 before", "party_2 1 before", "party_2 2 after"],
                                          "still needed": 1}]


def test_x33_self_amendment_uses_the_prior_version_and_excludes_the_target():
    st = MemoryStore()
    System(ROOT / "experiments/delay/systems/change-own").run(st, log=quiet)
    K = [dict(e) for e in read(st)]
    logs = x33.Logs(K)
    k, = logs.streams["a"]
    (initial, old), (change, new) = logs.versions["a"]
    assert change == k and old == K[k]["coord"]["criterion"] and new != old
    assert logs.criterion_cut("a", k) == (old, 1)
    assert logs.criterion_cut("a", k + 1) == (new, 1)
    assert logs.criterion_cut("a", k - 1) == (old, 2)
    with pytest.raises(ValueError, match="No criterion"):
        logs.criterion_cut("a", initial)
    # A damaged reference must affect only the comparison. The active specification
    # and the streams it declares are recovered independently of this field.
    K[k] = {**K[k], "coord": {**K[k]["coord"], "criterion": new}}
    row = next(r for r in x33.study_record("change-own", K) if r["abstraction"] == "a")
    assert row["version"] == 1 and row["version recovered"] == 0
    assert row["true in every order"] == row["events"] == 1


def test_x33_displaced_cuts_distinguish_false_from_failed_evaluations():
    """Reproduce a failing control on an archived record, including the two overlapping event counts."""
    with gzip.open(ROOT / "examples/computability/goldbach-governed-convolution/results/records.json.gz") as f:
        K = json.load(f)["no_trigger"]
    rows = x33.study_record("archive/goldbach-governed-convolution/no_trigger", K)
    answer = next(r for r in rows if r["abstraction"] == "answer")
    assert answer["events"] == answer["true in every order"] == 2
    assert answer["verdicts changed"] == 6
    assert answer["events with a changed verdict"] == answer["events with an evaluation failure"] == 2
    failures = answer["evaluation failures"]
    assert len(failures) == 4
    assert {(f["position"], f["stream"], f["shift"]) for f in failures} == {
        (k, b, -1) for k in (24, 27) for b in ("left", "right")}
    assert all(f["error"] == "SpecError" and "IndexError" in f["message"] for f in failures)


def test_x33_counts_keep_scoped_totals_and_boolean_outcomes_separate():
    records = stored("separate-logs", "corpus.json")
    c = stored("separate-logs", "least.json")
    summary = x33.summarize(records, c)
    expected = stored("separate-logs", "summary.json")
    # corpus.json sorts record names. The original summary follows the execution order of the corpus.
    for report in (summary, expected):
        report["counts"]["outside the scope"].sort(key=lambda r: (r["record"], r["abstraction"], r["version"]))
    assert summary == expected
    n = summary["counts"]
    assert (n["events in the scope"], n["comparisons in the scope"], n["streams in the scope"]) == (4099, 6652, 5441)
    assert (n["events"], n["comparisons"], n["streams"]) == (4279, 8046, 6460)
    assert (n["verdicts changed"], n["verdicts unchanged"], n["evaluation failures"]) == (1090, 810, 14)
    assert n["cuts moved"] == n["verdicts changed"] + n["verdicts unchanged"] + n["evaluation failures"] == 1914
    assert (n["events with a changed verdict"], n["events with an evaluation failure"]) == (636, 8)
    # With only failed evaluations, P3 has no witness.
    failed_only = [r for rs in records.values() for r in rs if r.get("evaluation failures")]
    assert failed_only and all(r["events with a changed verdict"] == r["events"] for r in failed_only)
    controls = [{**r, "cuts moved": len(r["evaluation failures"]), "verdicts changed": 0,
                 "events with a changed verdict": 0} for r in failed_only]
    assert not x33.summarize({"failed only": controls}, c)["P3"]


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
