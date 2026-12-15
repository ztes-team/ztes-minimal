"""Shared fixtures of the tests: example paths, a quiet log, a small system written on the fly."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))                # so that tests can import this module

from ztes.system.system import System

ROOT = Path(__file__).parent.parent
SQRT2 = ROOT / "examples" / "sqrt2"
FACTOR = ROOT / "examples" / "factorization"
COUNTER = Path(__file__).parent / "systems" / "counter"
# every system under examples/, by its path relative to it (e.g. "sqrt2", "physics/path-sums/barrier")
EXAMPLES = sorted(p.parent.relative_to(ROOT / "examples").as_posix() for p in (ROOT / "examples").rglob("system.json"))
quiet = lambda *_: None


@pytest.fixture
def system():
    """The √2 system, used by many tests of the substrate."""
    return System(SQRT2)


def make_system(tmp_path, system_json, files):
    """Write a small system to a temporary directory and load it."""
    root = tmp_path / "sys"
    (root / "abstractions").mkdir(parents=True)
    (root / "system.json").write_text(json.dumps(system_json))
    (root / "DESIGN.md").write_text("test")
    for rel, content in files.items():
        f = root / "abstractions" / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(content))
    return System(root)


@pytest.fixture(scope="session", autouse=True)
def stand_in_llm():
    """The stand-in language model of examples/llm-tour, for every test: LLM_BASE_URL points to it
    unless a test removes it. It answers by the number of the request, so every run is the same."""
    import os
    sys.path.insert(0, str(ROOT / "examples" / "llm-tour"))
    from stand_in import StandIn
    saved = {k: os.environ.get(k) for k in ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY")}
    with StandIn() as s:
        os.environ.update(LLM_BASE_URL=s.url, LLM_MODEL="stand-in")
        os.environ.pop("LLM_API_KEY", None)
        yield s
    for k, v in saved.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v


# ---- a fast subset: python -m pytest -m "not slow" ------------------------------------------
# The slow tests run systems many times: by workers, under random schedules, with killed workers,
# on every store and configuration, and the longer experiments. The full suite still runs them all.
SLOW_FILES = {"test_workers.py", "test_config.py", "test_experiments.py", "test_halting.py"}
SLOW_WORDS = ("main_experiment", "under_random_schedules", "killed")


def pytest_collection_modifyitems(config, items):
    import pytest
    for item in items:
        if item.path.name in SLOW_FILES or any(w in item.name for w in SLOW_WORDS):
            item.add_marker(pytest.mark.slow)
