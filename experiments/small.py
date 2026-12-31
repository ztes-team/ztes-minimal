"""Helpers that write a small system of a registered study: the authoring form, one call per system.

Used by the generate.py of experiments/delay/systems and experiments/separate-logs/systems.
"""
import json
import os
import shutil

PLAN = [{"phase": 1}, {"phase": 2}, {"phase": 3}]
SELF = {"k": {"from": "$self", "select": "count", "note": "how many events this abstraction has recorded"}}


def put(path, x):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(x if isinstance(x, str) else json.dumps(x, indent=2, ensure_ascii=False) + "\n")


def spec(note, context, result, returns=None, candidate=None, constants=None, **body):
    """An ontology (returns) or a criterion (candidate) in the authoring form."""
    d = {"note": note}
    if constants:
        d["constants"] = constants
    d["inputs"] = {"context": context, **({"candidate": {"name": "w", "type": candidate}} if candidate else {})}
    if returns:
        d["returns"] = returns
    return {**d, "body": {**body, "result": result}}


def system(name, title, types, bindings, abstractions, expect, design, constants=None, sources=None, study=""):
    """abstractions: name → {"ontology.v1": …, "criterion.v1": …, …}; design: the text of DESIGN.md."""
    shutil.rmtree(name, ignore_errors=True)
    put(f"{name}/system.json", {"system": name, "title": title, "abstractions": list(abstractions), "types": types,
                                **({"constants": constants} if constants else {}), **({"sources": sources} if sources else {}),
                                "bindings": {**SELF, **bindings}, "plan": PLAN, "expect": expect})
    for a, files in abstractions.items():
        for f, x in files.items():
            put(f"{name}/abstractions/{a}/{f}.json", x)
    put(f"{name}/DESIGN.md", f"# {title}\n\n*Written by [`generate.py`](../generate.py) for study [{study}](../../DESIGN.md).*\n\n{design.strip()}\n")


count = lambda a: {f"n_{a}": {"from": a, "select": "count", "note": f"events of {a} recorded so far"}}
every = lambda a, t: {f"all_{a}": {"from": a, "select": "all", "type": t}}
