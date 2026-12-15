"""Write docs/constructs.md: for each construct of the language reference, the systems that use it.

The index is computed from the files of examples/ and tests/systems/, so it cannot drift from them;
tests/test_language.py checks that the committed page equals a fresh one. Run after adding or
changing a system:

    python tools/constructs_index.py
"""
import ast
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = [ROOT / "examples", ROOT / "tests" / "systems"]
OUT = ROOT / "docs" / "constructs.md"
SHOWN = 6                                                      # systems listed per construct

BASIC = ("integer", "rational", "boolean", "text", "json", "specification")

# (section, construct, anchor in language.md); the order of the page
CONSTRUCTS = [
    ("Layer 2", "`types`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`constants`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`derived`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`bindings` (declared)", "layer-2-the-system-systemjson"),
    ("Layer 2", "`kpi`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`sources`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`admission_limit`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`abstraction.json`", "layer-2-the-system-systemjson"),
    ("Layer 2", "step `phase: 3` with `max_admissions`", "layer-2-the-system-systemjson"),
    ("Layer 2", "step `govern`", "layer-2-the-system-systemjson"),
    ("Layer 2", "step `kpi`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`expect.any_schedule`", "layer-2-the-system-systemjson"),
    ("Layer 2", "`expect.last`", "layer-2-the-system-systemjson"),
    ("Layer 2", "constant `$specifications`", "layer-2-the-system-systemjson"),
] + [("Layer 2", f'type `"{t}"`', "layer-2-the-system-systemjson") for t in BASIC] + [
    ("Layer 2", "type `{ list: … }`", "layer-2-the-system-systemjson"),
    ("Layer 2", "type `{ record: … }`", "layer-2-the-system-systemjson"),
    ("Layer 3", "computed ontology", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "boundary ontology", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "external boundary ontology", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "`requires`", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "`body_file`", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "recorded-form fields written by the author", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "context as a list of declared bindings", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "context naming a declared binding", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
] + [("Layer 3", f'`select: "{s}"`', "layer-3-a-specification-criterionvkjson-ontologyvkjson")
     for s in ("last", "first", "one", "all", "count", "exists", "map")] + [
    ("Layer 3", f"binding `{f}`", "layer-3-a-specification-criterionvkjson-ontologyvkjson")
    for f in ("where", "default", "key", "value", "window", "frozen")] + [
    ("Layer 3", '`from` a list of lineages', "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", '`from: "$self"`', "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 3", "carried specifications `{ list: \"specification\" }`", "layer-3-a-specification-criterionvkjson-ontologyvkjson"),
    ("Layer 4", "body as expressions", "layer-4-the-body-language-a-subset-of-python"),
    ("Layer 4", "body as a function", "layer-4-the-body-language-a-subset-of-python"),
    ("Layer 4", "`lib.py`", "layer-4-the-body-language-a-subset-of-python"),
] + [("Layer 4", label, "layer-4-the-body-language-a-subset-of-python") for label in (
    "`for`", "`for … else`", "`break`", "`continue`", "augmented assignment", "annotated assignment",
    "`:=`", "comprehension", "f-string", "method of a value")]

NODES = {"`for`": ast.For, "`break`": ast.Break, "`continue`": ast.Continue,
         "augmented assignment": ast.AugAssign, "annotated assignment": ast.AnnAssign, "`:=`": ast.NamedExpr,
         "comprehension": (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp),
         "f-string": ast.JoinedStr}


def system_of(path):
    """The directory of the system a file belongs to: the nearest one with a system.json."""
    for p in path.parents:
        if (p / "system.json").exists():
            return p
    return None


def types_in(t, found):
    """The forms of type t, added to found."""
    if isinstance(t, str):
        found.add(f'type `"{t}"`' if t in BASIC else None)
    elif isinstance(t, dict) and "list" in t:
        found.add("type `{ list: … }`")
        if t["list"] == "specification":
            found.add("carried specifications `{ list: \"specification\" }`")
        types_in(t["list"], found)
    elif isinstance(t, dict) and "record" in t:
        found.add("type `{ record: … }`")
        for u in t["record"].values():
            types_in(u, found)


def binding_in(b, found):
    """The constructs of one binding (or a reference to a declared one), added to found."""
    if isinstance(b, str):
        found.add("context naming a declared binding")
        return
    found.add(f'`select: "{b["select"]}"`')
    for f in ("where", "default", "key", "value", "window", "frozen"):
        if f in b:
            found.add(f"binding `{f}`")
    src = b["from"] if isinstance(b["from"], list) else [b["from"]]
    if isinstance(b["from"], list):
        found.add("`from` a list of lineages")
    if "$self" in src:
        found.add('`from: "$self"`')
    if "type" in b:
        types_in(b["type"], found)


def constructs_of(root):
    """Every construct one system uses."""
    found = set()
    d = json.loads((root / "system.json").read_text(encoding="utf8"))
    for key, label in (("types", "`types`"), ("constants", "`constants`"), ("derived", "`derived`"),
                       ("bindings", "`bindings` (declared)"), ("kpi", "`kpi`"), ("sources", "`sources`"),
                       ("admission_limit", "`admission_limit`")):
        if d.get(key):
            found.add(label)
    for t in d.get("types", {}).values():
        types_in(t, found)
    for b in d.get("bindings", {}).values():
        binding_in(b, found)
    for step in d.get("plan", []):
        if "max_admissions" in step:
            found.add("step `phase: 3` with `max_admissions`")
        if "govern" in step:
            found.add("step `govern`")
        if step.get("kpi"):
            found.add("step `kpi`")
    for k in ("any_schedule", "last"):
        if k in d.get("expect", {}):
            found.add(f"`expect.{k}`")
    if '"$specifications"' in json.dumps(d.get("constants", {})):
        found.add("constant `$specifications`")
    if (root / "lib.py").exists():
        found.add("`lib.py`")
    for adir in sorted((root / "abstractions").glob("*")):
        if not adir.is_dir():
            continue
        if (adir / "abstraction.json").exists():
            found.add("`abstraction.json`")
            for b in json.loads((adir / "abstraction.json").read_text(encoding="utf8")).get("bindings", {}).values():
                binding_in(b, found)
        if (adir / "lib.py").exists():
            found.add("`lib.py`")
        for f in sorted(adir.glob("*.v*.json")):
            s = json.loads(f.read_text(encoding="utf8"))
            if f.name.startswith("ontology."):
                found.add("external boundary ontology" if "external" in s else
                          "boundary ontology" if s.get("boundary") else "computed ontology")
            if "requires" in s:
                found.add("`requires`")
            if "body_file" in s:
                found.add("`body_file`")
            if any(k in s for k in ("abstraction", "role", "version", "library")):
                found.add("recorded-form fields written by the author")
            ctx = s["inputs"]["context"]
            if isinstance(ctx, list):
                found.add("context as a list of declared bindings")
            else:
                for b in ctx.values():
                    binding_in(b, found)
            if "returns" in s:
                types_in(s["returns"], found)
            if isinstance(s.get("body"), dict):
                found.add("body as expressions")
                for e in s["body"].values():
                    python_in(ast.parse(e, mode="eval"), found)
            if f.with_suffix(".py").exists():
                found.add("body as a function")
    for py in sorted(root.glob("**/*.py")):
        if py.name == "lib.py" or "/abstractions/" in py.as_posix():
            python_in(ast.parse(py.read_text(encoding="utf8")), found)
    found.discard(None)
    return found


def python_in(tree, found):
    """The constructs of Layer 4 in a parsed body or library, added to found."""
    for n in ast.walk(tree):
        for label, kind in NODES.items():
            if isinstance(n, kind):
                found.add(label)
        if isinstance(n, ast.For) and n.orelse:
            found.add("`for … else`")
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            found.add("method of a value")


def systems():
    """Every system of examples/ and tests/systems/, smallest first (by number of specifications)."""
    roots = sorted({p.parent for d in SOURCES for p in d.glob("**/system.json")})
    return sorted(roots, key=lambda r: (len(list(r.glob("abstractions/*/*.v*.json"))), r.as_posix()))


def render():
    users = defaultdict(list)
    for root in systems():
        for c in constructs_of(root):
            users[c].append(root)
    lines = ["# Where each construct is used",
             "",
             "For each construct of the [language reference](language.md), the systems that use it, the",
             f"smallest first (at most {SHOWN}). The page is written by `tools/constructs_index.py` from the",
             "files of `examples/` and `tests/systems/`; a test checks that it is up to date.",
             ""]
    section = None
    for sec, label, anchor in CONSTRUCTS:
        if sec != section:
            section = sec
            lines += ["", f"## {sec}", "", "| Construct | Used in |", "|---|---|"]
        roots = users.get(label, [])
        shown = ", ".join(f"[{r.relative_to(ROOT).as_posix()}](../{r.relative_to(ROOT).as_posix()})"
                          for r in roots[:SHOWN])
        more = f" and {len(roots) - SHOWN} more" if len(roots) > SHOWN else ""
        lines.append(f"| [{label}](language.md#{anchor}) | {shown or '—'}{more} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf8")
    print(f"wrote {OUT.relative_to(ROOT)}")
