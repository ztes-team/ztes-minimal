"""§4.3.4, Lemma 6 and §8.7. Enumerate the histories before a first release."""
from collections import Counter
from itertools import combinations, product
from pathlib import Path

from ztes.model import judge, realize
from ztes.model.view import Record
from ztes.substrate.lookups import active, load
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read
from ztes.system.report import check_expect
from ztes.system.system import System

HERE = Path(__file__).resolve().parents[1] / "examples" / "inspection"
LEFT = [(2, True), (2, False), (1, True)]
RIGHT = [(1, True), (2, False), (2, True)]


def quiet(*args):
    pass


def schedules(i, j):
    for left in combinations(range(i + j), i):
        yield tuple("left" if n in left else "right" for n in range(i + j))


def projection(i, j):
    """Compute from the domain table, independently of the Z0 specifications."""
    if i == 0 or j == 0:
        return None
    a, b = LEFT[i - 1], RIGHT[j - 1]
    return min(a[0], b[0]), a[1] and b[1]


def test_default_plan():
    system, store = System(HERE), MemoryStore()
    assert system.check(log=quiet) == []
    system.run(store, log=quiet)
    C = read(store)
    assert len(C) == 14
    assert [e["coord"]["abstraction"] for e in C[7:10]] == ["left", "right", "release"]
    assert C[9]["payload"] == {"grade": 1}
    assert check_expect(system, C, log=quiet) == []
    assert verify(C) == []


def test_each_interleaving_and_each_verdict():
    system = System(HERE)
    totals = Counter()
    by_cut = {}
    fibers = Counter()
    signatures = {}
    status_with_grade = set()
    positions = {}
    for i, j in product(range(4), repeat=2):
        view = projection(i, j)
        expected = None if view is None else {"grade": view[0]}
        outcome = "Not Yet" if view is None else ("admitted" if view[1] else "false")
        by_cut[i, j] = outcome
        for schedule in schedules(i, j):
            store = MemoryStore()
            z0 = system.run(store, log=quiet, plan=[{"phase": 1}, {"phase": 2}])
            assert len(read(store)) == 7  # genesis and six registrations
            for side in schedule:
                assert z0.execute(side)[0] == "admitted"
            prefix = Record.of(read(store))
            omega = load(prefix, active(prefix, "release", "ontology"))
            tau = load(prefix, active(prefix, "release", "criterion"))
            if (i, j) == (1, 1):
                positions[schedule] = {e["coord"]["abstraction"]: e["coord"]["n"]
                                       for e in prefix if e["coord"]["kind"] == "exec"}
            proposed = realize(prefix, omega)
            assert proposed == expected
            # Offline probes of the total criterion. A pending execution skips it.
            answers = tuple(judge(prefix, tau, {"grade": w}) for w in (1, 2))
            for w, answer in enumerate(answers, 1):
                assert answer is (view is not None and view[1] and w == view[0])
            for w in (-1, 0, 3):
                assert judge(prefix, tau, {"grade": w}) is False
            m = None if proposed is None else proposed["grade"]
            signature = m, answers
            assert signatures.setdefault(view, signature) == signature
            fibers[view] += 1
            status, payload = z0.execute("release")
            assert (status, payload) == (outcome, expected)
            totals[status] += 1
            status_with_grade.add((status, m if status == "admitted" else None))
            record = read(store)
            assert len(record) == len(prefix) + int(outcome == "admitted")
            if outcome == "admitted":
                assert record[-1]["payload"] == expected
                after = Record.of(record)
                assert realize(after, omega) is None
                assert judge(after, tau, proposed) is False
                assert z0.execute("release")[0] == "Not Yet"
                assert len(read(store)) == len(record)
            assert verify(record) == []
    assert Counter(by_cut.values()) == {"Not Yet": 7, "admitted": 4, "false": 5}
    assert totals == {"Not Yet": 7, "admitted": 30, "false": 32}
    assert positions == {("left", "right"): {"left": 7, "right": 8},
                         ("right", "left"): {"left": 8, "right": 7}}
    assert fibers == {None: 7, (1, False): 13, (1, True): 26, (2, False): 19, (2, True): 4}
    # Distinct views must be distinguishable by a realized grade or a judgment.
    assert len(set(signatures.values())) == len(signatures) == 5
    assert len({m for m, _ in signatures.values()}) == 3
    assert len({answers for _, answers in signatures.values()}) == 3
    assert all(len({a[k] for _, a in signatures.values()}) == 2 for k in (0, 1))
    assert len(status_with_grade) == 4


def test_full_report_schedules_with_one_attempt():
    """Each of 20 complete report orders has seven distinct attempt positions."""
    system = System(HERE)
    totals, admitted = Counter(), Counter()
    for schedule in schedules(3, 3):
        for cut in range(7):
            store = MemoryStore()
            z0 = system.run(store, log=quiet, plan=[{"phase": 1}, {"phase": 2}])
            for side in schedule[:cut]:
                assert z0.execute(side)[0] == "admitted"
            i = schedule[:cut].count("left")
            view = projection(i, cut - i)
            status, payload = z0.execute("release")
            assert status == ("Not Yet" if view is None else ("admitted" if view[1] else "false"))
            assert payload == (None if view is None else {"grade": view[0]})
            totals[status] += 1
            if status == "admitted":
                admitted[payload["grade"]] += 1
            for side in schedule[cut:]:
                assert z0.execute(side)[0] == "admitted"
            record = read(store)
            assert len(record) == 13 + int(status == "admitted")
            assert verify(record) == []
    assert totals == {"Not Yet": 50, "false": 50, "admitted": 40}
    assert admitted == {1: 36, 2: 4}


def test_limits_of_the_two_projections():
    assert projection(1, 1) == (1, True)
    assert projection(2, 1) == (1, False)
    assert projection(3, 1) == projection(1, 1)
    assert LEFT[0] != LEFT[2]  # the lost source also has a different reported grade


def test_a_different_cut_can_change_the_release():
    system, store = System(HERE), MemoryStore()
    z0 = system.run(store, log=quiet, plan=[{"phase": 1}, {"phase": 2}])
    for side in ("left", "right", "right", "right"):
        assert z0.execute(side)[0] == "admitted"
    assert z0.execute("release") == ("admitted", {"grade": 2})
    for _ in range(2):
        assert z0.execute("left")[0] == "admitted"
    C = read(store)
    assert check_expect(system, C, log=quiet, any_schedule=True) == []
    assert verify(C) == []
