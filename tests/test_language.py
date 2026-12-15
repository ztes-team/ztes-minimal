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
