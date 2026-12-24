"""Rule L3-11 and what it protects. The address of a specification is computed from canonical JSON,
with the keys sorted, so it does not record the order of the expressions of a body; the expressions
are evaluated in order. A specification that defined a name twice could therefore have two meanings
under one address. With every name defined once, a different order either gives the same value or
uses a name before it is defined, and the validator refuses it."""
from ztes.model import validation
from ztes.model.language import evaluate
from ztes.substrate.events import addr
from ztes.system.system import System

from conftest import SQRT2


def criterion(body):
    s = dict(System(SQRT2).specs["lower/criterion.v1"])
    return {**s, "body": body}


def resorted(spec):
    return {**spec, "body": dict(sorted(spec["body"].items()))}


def test_the_address_does_not_record_the_order_of_a_body():
    s = criterion({"m": "lower + upper", "result": "w * w < 2 and lower < w < upper and w < m"})
    t = {**s, "body": {"result": s["body"]["result"], "m": s["body"]["m"]}}
    assert list(s["body"]) != list(t["body"]) and addr(s) == addr(t)


def test_a_name_defined_twice_could_change_the_value_under_one_address():
    """Without L3-11 the two orders of this body would share an address and give 1 and 2."""
    body = {"b": "a", "a": "a + 1", "result": "b"}
    assert addr(body) == addr(dict(sorted(body.items())))
    assert evaluate(body, {"a": 1}) == 1 and evaluate(dict(sorted(body.items())), {"a": 1}) == 2
    refused = validation.problems(criterion({"lower": "lower + 1", "result": "w < lower"}))
    assert refused and "[rule L3-11]" in refused[0]


def test_with_names_defined_once_a_different_order_is_refused_not_reinterpreted():
    s = criterion({"m": "(lower + upper) / 2", "result": "w * w < 2 and lower < w < upper and w != m"})
    assert validation.problems(s) == []
    reordered = {**s, "body": {"result": s["body"]["result"], "m": s["body"]["m"]}}
    assert addr(reordered) == addr(s)
    found = validation.problems(reordered)
    assert found and "[rule L3-10]" in found[0]
