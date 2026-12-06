"""The repair of llm-organize: several sets from one answer, and a set named again at the same tour
is a known outcome, not repaired twice."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).parent.parent / "examples" / "llm-organize"
_spec = importlib.util.spec_from_file_location("llm_organize_lib", HERE / "lib.py")   # not "lib": other examples have one
lib = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(lib)

INST = json.loads((HERE / "instances" / "n30-s6.json").read_text())
D, A, B, P = INST["D"], INST["A"], INST["B"], INST["PAIRS"]


def stuck():
    w = lib.descend(lib.construct(D, A, B, P), D, A, B, P)
    return {"walk": w, "length": lib.evaluate(w, D, A, B, P)[1]}


def answer(text, s, call=1):
    return {"call": call, "input": {"task": {"stall": s["walk"], "length": s["length"]}}, "output": {"content": text}}


def test_parse_lists_reads_every_inner_list():
    assert lib.parse_lists("0.4 [5, 7]\n0.6 [3]") == [[5, 7], [3]]
    assert lib.parse_lists("[[1, 2], [3]]") == [[1, 2], [3]]


def test_several_sets_and_the_memo():
    s = stuck()
    r = lib.repair_verdict(answer("0.5 [5, 7, 13]\n0.3 [13, 7, 5]\n0.2 [0, 4]\n[9, 26]", s), 10, 6, [], D, A, B, P)
    assert r["sets"] == [[5, 7, 13], [9, 26]] and r["known"] == 1 and len(r["lengths"]) == 2
    assert r["length"] == min(x for x in r["lengths"] if x > 0)
    again = lib.repair_verdict(answer("[7, 13, 5]", s, 2), 10, 6, lib.memo_of(s["walk"], [r], [answer("", s)]), D, A, B, P)
    assert again["sets"] == [] and again["known"] == 1 and again["reason"] == "every set named was already tried at this tour"


def test_one_set_reads_the_last_list():
    s = stuck()
    r = lib.repair_verdict(answer("not [5, 7] but [9, 26]", s), 10, 1, [], D, A, B, P)
    assert r["sets"] == [[9, 26]]


def test_the_random_control_is_seeded_by_the_request_and_the_run():
    _spec2 = importlib.util.spec_from_file_location("llm_organize_random", HERE / "random_sets.py")
    rs = importlib.util.module_from_spec(_spec2)
    _spec2.loader.exec_module(rs)
    text = "Name the cities, at most 10, ... The stuck tour, of length 1405: [0, 3, 1, 2, 5, 4, 7, 6, 9, 8, 11, 10]."
    a = rs.answer(text, "run-1")
    assert a == rs.answer(text, "run-1") and a != rs.answer(text, "run-2")
    sets = lib.parse_lists(a)
    assert len(sets) == 6 and all(3 <= len(x) <= 10 and 0 not in x for x in sets)
