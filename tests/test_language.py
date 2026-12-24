"""docs/language.md and docs/schema/ agree with the files of the examples and with the code.

* every system.json, abstraction.json and specification file of examples/ and tests/systems/ is
  valid under the JSON Schema of its layer;
* the closed lists of the grammar (select, basic types, SAFE functions) are those of the code;
* every row of the table "Is this body allowed?" gets the verdict it states from the checker.

If one of these fails, the reference page no longer describes the code: change both together.
"""
import json
import re
from pathlib import Path

import pytest

from ztes.model import epistemic, language, types

ROOT = Path(__file__).resolve().parent.parent
DOC = (ROOT / "docs" / "language.md").read_text(encoding="utf8")
SCHEMA = {n: json.loads((ROOT / "docs" / "schema" / f"{n}.schema.json").read_text(encoding="utf8"))
          for n in ("system", "abstraction", "specification")}
SOURCES = [ROOT / "examples", ROOT / "tests" / "systems"]


def files(pattern):
    """The files under examples/ and tests/systems/ that match a glob pattern, sorted."""
    return sorted(p for d in SOURCES for p in d.glob(pattern))


def validator(schema, ref=None):
    """A validator for a schema, or for one of its $defs."""
    jsonschema = pytest.importorskip("jsonschema")
    if ref is not None:
        schema = {**{k: v for k, v in schema.items() if k != "oneOf"}, "$ref": ref}
    return jsonschema.Draft7Validator(schema)


def problems(v, path):
    """The schema errors of one JSON file, located."""
    data = json.loads(path.read_text(encoding="utf8"))
    return [f"{path.relative_to(ROOT)}: {e.message[:200]}" for e in v.iter_errors(data)]


def test_every_system_json_follows_layer_2():
    v = validator(SCHEMA["system"])
    found = files("**/system.json")
    assert found
    assert [p for f in found for p in problems(v, f)] == []


def test_every_abstraction_json_follows_layer_2():
    v = validator(SCHEMA["abstraction"])
    assert [p for f in files("**/abstractions/*/abstraction.json") for p in problems(v, f)] == []


def test_every_specification_follows_layer_3():
    found = files("**/abstractions/*/*.v*.json")
    assert found
    out = []
    for role in ("criterion", "ontology"):
        v = validator(SCHEMA["specification"], f"#/$defs/{role}")
        out += [p for f in found if f.name.startswith(role + ".v") for p in problems(v, f)]
    assert out == []


@pytest.mark.parametrize("bad", [
    {"system": "s", "abstractions": ["a"], "plan": [{"phase": 4}]},
    {"system": "s", "abstractions": ["a"], "bindings": {"b": {"from": "a", "select": "latest"}}},
    {"system": "s", "abstractions": ["a"], "types": {"T": {"tuple": "integer"}}},
    {"system": "s", "abstractions": []},
    {"abstractions": ["a"]},
])
def test_the_schema_refuses_what_the_grammar_excludes(bad):
    assert list(validator(SCHEMA["system"]).iter_errors(bad))


def test_the_closed_lists_of_the_grammar_are_those_of_the_code():
    binding = SCHEMA["system"]["$defs"]["binding"]["properties"]
    assert binding["select"]["enum"] == list(epistemic.SELECT)
    basic = SCHEMA["system"]["$defs"]["type"]["anyOf"][0]["enum"]
    assert set(basic) == set(types.BASIC)
    safe = re.search(r"SAFE\s+::=(.*?)\n\n", DOC, re.S).group(1)
    assert set(re.findall(r'"(\w+)"', safe)) == set(language.SAFE)
    for name in epistemic.SELECT:
        assert f'"{name}"' in DOC
    for name in types.BASIC:
        assert f'"{name}"' in DOC


def body_table():
    """The rows of the table "Is this body allowed?": (function source, allowed?)."""
    part = DOC.split("### Is this body allowed?", 1)[1].split("\n\n", 2)[1]
    rows = []
    for line in part.splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        lines = [s.strip().strip("`") for s in cells[0].split(" / ")]
        rows.append(("\n    ".join(lines), cells[1].startswith("yes")))
    return rows


@pytest.mark.parametrize("src, allowed", body_table())
def test_the_table_of_bodies_matches_the_checker(src, allowed):
    found = language.problems(src, set(language.SAFE))
    assert (not found) == allowed, found


SAMPLES = {
    "Pattern": {"ref": "p1", "kind": "pattern", "roles": [{"name": "center", "type": "integer"}],
                "applicability": {"modulus": 16, "residue": 1}, "test": "applies",
                "versions": {"plan": 1}, "evidence": ["d1"], "origin": "discovered",
                "warrant": "certified", "scope": {"remainder": 1}, "goal": "", "certificate": None,
                "content": {"mask": [1, 7, 9, 15]}},
    "Match": {"ref": "m1", "pattern": "p1", "prefix": 40, "bind": {"center": "e35"}, "applies": True,
              "reason": ""},
    "Analogy": {"ref": "a1", "source": "e14", "target": "e26", "via": "orbit", "reduce_source": "orbit/ontology.v1",
                "reduce_target": "orbit/ontology.v1", "image_source": [1, 2], "image_target": [1, 2],
                "analogous": True, "transferred": {"clause": [3, -4]}},
    "Adaptation": {"ref": "c1", "pattern": "p1", "match": "m1", "authority": "plan/criterion.v1",
                   "specifications": []},
}


def test_the_types_of_the_proposed_constructs_are_valid_and_decode():
    from ztes.system.authoring import _resolve_type
    doc = json.loads((ROOT / "docs" / "schema" / "constructs.types.json").read_text(encoding="utf8"))
    named = doc["types"]
    assert set(SAMPLES) <= set(named)
    for name, sample in SAMPLES.items():
        t = _resolve_type(name, named)
        assert types.valid(t), name
        assert types.decode(t, sample) is not None
        assert f"P{list(SAMPLES).index(name) + 2}" in DOC


def expression_table():
    """The rows of the table of expressions: (expression, allowed?)."""
    part = DOC.split("**Both forms obey the same rules.**", 1)[1].split("\n\n", 2)[1]
    rows = []
    for line in part.splitlines()[2:]:
        cells = [c.strip() for c in line.strip("|").split("|")]
        rows.append((cells[0].strip("`"), cells[1].startswith("yes")))
    return rows


@pytest.mark.parametrize("expr, allowed", expression_table())
def test_the_table_of_expressions_matches_the_checker(expr, allowed):
    assert (not language.expression_problems(expr)) == allowed


def test_an_expression_body_with_lambda_is_refused_before_it_is_recorded():
    from ztes.model.validation import problems
    spec = {"role": "ontology", "abstraction": "a", "version": 1, "partial": True, "criterion": "a/criterion.v1",
            "inputs": {"context": {}}, "returns": "integer", "body": {"result": "(lambda t: t)(1)"}}
    assert any("Lambda" in p for p in problems(spec))
    spec["body"] = {"result": "(1).__class__"}
    assert any("underscore" in p for p in problems(spec))


GRAMMAR = ROOT / "tests" / "systems" / "grammar"


def test_the_grammar_system_runs_meets_its_end_and_replays(tmp_path):
    """tests/systems/grammar executes the constructs of the reference that no example uses."""
    from ztes.substrate.replay import verify
    from ztes.substrate.store import DiskStore, read
    from ztes.system.report import check_expect
    from ztes.system.system import System
    system = System(GRAMMAR)
    assert system.check(log=lambda *_: None) == []
    store = DiskStore(tmp_path)
    system.run(store, None, log=lambda *_: None)
    C = read(store)
    assert check_expect(system, C, log=lambda *_: None) == []
    assert verify(C) == []


def test_every_construct_of_the_grammar_is_executed_somewhere():
    """Every select, every basic type and the less common statements of Layer 4 occur in a system
    that the tests run, so the grammar describes nothing that is never executed."""
    selects, basics, nodes = set(), set(), set()

    def walk_type(t):
        if isinstance(t, str):
            basics.add(t)
        elif isinstance(t, dict) and "list" in t:
            walk_type(t["list"])
        elif isinstance(t, dict) and "record" in t:
            for u in t["record"].values():
                walk_type(u)

    def walk(o):
        if isinstance(o, dict):
            if "select" in o and "from" in o:
                selects.add(o["select"])
            for k, v in o.items():
                if k in ("type", "returns"):
                    walk_type(v)
                elif k == "types":
                    for x in v.values():
                        walk_type(x)
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for f in files("**/system.json") + files("**/abstractions/*/*.v*.json"):
        walk(json.loads(f.read_text(encoding="utf8")))
    import ast
    for f in files("**/abstractions/*/*.v*.py") + files("**/lib.py"):
        for n in ast.walk(ast.parse(f.read_text(encoding="utf8"))):
            nodes.add(type(n).__name__)
            if isinstance(n, ast.For) and n.orelse:
                nodes.add("For-else")
    assert selects == set(epistemic.SELECT)
    assert set(types.BASIC) <= basics
    assert {"AnnAssign", "For-else", "NamedExpr", "AugAssign", "Break", "Continue"} <= nodes


def test_every_rule_named_by_the_code_is_in_the_reference():
    from ztes.model.rules import RULES
    for _, rule in RULES:
        anchor = f'<a id="{rule}"></a>' if "-" in rule else f"## Layer {rule[1]}."
        assert anchor in DOC, rule


def _specs():
    from ztes.system.system import System
    s = System(ROOT / "examples" / "sqrt2").specs
    return dict(s["lower/criterion.v1"]), dict(s["lower/ontology.v1"])


def _broken():
    """Malformed specifications, each with the rule its first message must name."""
    c, o = _specs()
    b = c["inputs"]["context"]["lower"]
    cases = [
        ({**c, "body": {"result": "(lambda t: t)(1)"}}, "L4"),
        ({**c, "body": {"result": "w.__class__"}}, "L4-2"),
        ({**c, "body": {"result": "w +"}}, "L4"),
        ({**c, "body": {"result": "nothing"}}, "L3-10"),
        ({**c, "body": {"x": "1"}}, "L3-10"),
        ({**c, "body": {"lower": "1", "result": "w < lower"}}, "L3-11"),
        ({**c, "inputs": {**c["inputs"], "context": {**c["inputs"]["context"], "sum": {"from": "lower", "select": "count"}}}}, "L3-11"),
        ({**c, "constants": {"K": 1}, "derived": {"K": "2"}}, "L3-11"),
        ({**c, "inputs": {**c["inputs"], "context": {"lower": {k: v for k, v in b.items() if k != "default"}}}}, "L3-1"),
        ({**c, "inputs": {"context": c["inputs"]["context"]}}, "L3-1"),
        ({**c, "inputs": {**c["inputs"], "context": {"m": {"from": "lower", "select": "map"}}}}, "L3-5"),
        ({**c, "inputs": {**c["inputs"], "context": {"m": {"from": "lower", "select": "last", "window": 2,
                                                            "default": "1"}}}}, "L3-5"),
        ({**c, "inputs": {**c["inputs"], "context": {"m": {"from": "lower", "select": "all",
                                                            "where": "x > y"}}}}, "L3-4"),
        ({**c, "inputs": {**c["inputs"], "context": {"m": {"from": [], "select": "all"}}}}, "L3"),
        ({**c, "requires": {"lower": 1}}, "L3-6"),
        ({**c, "version": 0}, "L3-9"),
        ({**o, "partial": False}, "L3-2"),
        ({**o, "external": {"service": "s"}}, "L3-7"),
        ({**o, "boundary": True}, "L3-7"),
        ({k: v for k, v in o.items() if k != "criterion"}, "L3-9"),
        ({**o, "returns": {"tuple": "integer"}}, "L3"),
        ({**o, "body": "def f(lower, upper):\n    while lower:\n        pass\n    return None"}, "L4"),
        ({**o, "body": "def f(lower, upper):\n    return f(lower, upper)"}, "L4-3"),
        ({**o, "body": "def f(lower, upper):\n    return print(lower)"}, "L4-1"),
    ]
    return cases


@pytest.mark.parametrize("spec, rule", _broken())
def test_a_message_names_the_rule_it_breaks(spec, rule):
    from ztes.model.validation import problems
    found = problems(spec)
    assert found, spec
    assert all("[rule " in m for m in found), found
    assert any(m.endswith(f"[rule {rule}]") for m in found), found


def test_the_index_of_constructs_is_up_to_date():
    """docs/constructs.md is what tools/constructs_index.py writes from the systems as they are."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("constructs_index", ROOT / "tools" / "constructs_index.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert (ROOT / "docs" / "constructs.md").read_text(encoding="utf8") == tool.render(), \
        "run python tools/constructs_index.py"
    assert "| —" not in tool.render(), "a construct of the index is used by no system"


def test_the_editor_schemas_are_up_to_date_and_mapped():
    import importlib.util
    spec = importlib.util.spec_from_file_location("editor_schemas", ROOT / "tools" / "editor_schemas.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    for role in ("criterion", "ontology"):
        assert (ROOT / "docs" / "schema" / f"{role}.schema.json").read_text(encoding="utf8") == tool.render(role), \
            "run python tools/editor_schemas.py"
    mapped = json.loads((ROOT / ".vscode" / "settings.json").read_text(encoding="utf8"))["json.schemas"]
    for entry in mapped:
        assert (ROOT / entry["url"]).exists(), entry


def test_the_guide_names_the_same_lists_as_the_code():
    """writing-a-system.md explains the same parts with their reasons; its lists must not drift."""
    guide = (ROOT / "docs" / "writing-a-system.md").read_text(encoding="utf8")
    safe = re.search(r"only these functions:\n`([^`]*)`", guide).group(1)
    assert {x.strip() for x in safe.split(",")} == set(language.SAFE)
    for name in epistemic.SELECT:
        assert f"`{name}`" in guide, name
    for name in types.BASIC:
        assert f"`{name}`" in guide, name
