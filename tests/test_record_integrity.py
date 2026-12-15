"""Regression checks for the admission proof, the physical record and the verifier CLI."""
from copy import deepcopy
import os
import subprocess
import sys

import fakeredis
import pytest

from conftest import ROOT, quiet
from ztes.__main__ import main
from ztes.substrate import events
from ztes.substrate.replay import verify
from ztes.substrate.store import DiskStore, MemoryStore, RedisStore, read


@pytest.fixture
def trace(system):
    store = MemoryStore()
    system.run(store, log=quiet)
    return deepcopy(list(read(store)))


def seed(store, trace, missing=None):
    for n, event in enumerate(trace):
        if n != missing:
            assert store.put_if_absent(n, event)


def cli(*args, optimized=False):
    command = [sys.executable, *(["-O"] if optimized else []), "-m", "ztes", *map(str, args)]
    return subprocess.run(command, cwd=ROOT, text=True, capture_output=True,
                          env={**os.environ, "PYTHONIOENCODING": "utf-8"}, encoding="utf-8")


@pytest.mark.parametrize("optimized", [False, True])
def test_authoritative_checks_do_not_depend_on_debug(optimized, trace, tmp_path):
    result = cli("defects", optimized=optimized)
    assert result.returncode == 0 and "finds nothing" not in result.stdout, result.stdout
    assert result.stdout.count("stops at event") == 8
    assert result.stdout.count("lost       S1.2") == 1
    trace[-1]["payload"][0]["I"] += 1
    store = DiskStore(tmp_path)
    seed(store, trace)
    store.c.close()
    for options in ((), ("--judgments",)):
        result = cli("verify", tmp_path, *options, optimized=optimized)
        assert result.returncode == 1 and "criterion is false" in result.stdout, result


def test_optimized_admission_checks_the_specification_role():
    program = """
from ztes.substrate.z0 import Z0
from ztes.substrate.store import MemoryStore
z = Z0(MemoryStore(), {})
for admit, role in ((z.admit_criterion, "ontology"), (z.admit_ontology, "criterion")):
    try:
        admit({"role": role})
    except AssertionError:
        continue
    raise SystemExit("missing role check")
"""
    result = subprocess.run([sys.executable, "-O", "-c", program], cwd=ROOT, capture_output=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("field,value", [
    ("version", 2), ("version", True), ("role", "ontology"), ("abstraction", "other"),
    ("n", True), ("additional", "ignored"),
])
def test_coordinate_matches_payload_even_at_tip(trace, field, value):
    trace = trace[:2]
    trace[1]["coord"][field] = value
    for mode in (False, True):
        assert verify(trace, judgments_only=mode)[0][0] == 1


def test_genesis_is_mandatory_and_fixed(trace):
    spec = events.spec_event([], trace[1]["payload"])
    for wrong in (dict(events.genesis(), payload="changed"), spec):
        for mode in (False, True):
            assert verify([wrong], judgments_only=mode)[0][0] == 0
    assert verify([]) == []  # empty prefix in the model


def test_bad_structure_reported_at_its_own_position(trace):
    del trace[1]["coord"]["addr"]
    assert verify(trace)[0][0] == 1
    for bad in (None, {}, {"coord": None}, {"coord": [], "payload": "oops"}):
        assert verify([trace[0], bad])[0][0] == 1


def test_later_bad_address_cannot_change_an_earlier_prefix(trace):
    later = deepcopy(trace[1])
    later["coord"].update(n=len(trace), prev=events.link(trace))
    # A verifier indexing the entire input in advance would mask the real earlier address.
    assert [n for n, _ in verify(trace + [later])] == [len(trace)]


def test_disk_does_not_evict_history_when_notes_exceed_size_limit(trace, tmp_path):
    disk = DiskStore(tmp_path)
    seed(disk, trace)
    assert list(read(disk)) == trace
    disk.c.reset("size_limit", 90_000)
    disk.put_note("probe", "x" * 100_000)
    reopened = disk.again()
    assert list(read(reopened)) == trace
    assert not reopened.put_if_absent(0, events.genesis())
    reopened.c.close()
    disk.c.close()


def test_reopen_disables_legacy_eviction(tmp_path):
    import diskcache
    old = diskcache.Cache(tmp_path)
    old.close()
    disk = DiskStore(tmp_path)
    assert disk.c.eviction_policy == "none" and disk.c.cull_limit == 0
    disk.c.close()


def test_cli_does_not_create_missing_record(tmp_path, capsys):
    for path in (tmp_path / "does-not-exist", tmp_path):
        assert main(["verify", str(path)]) != 0
        assert not list(tmp_path.iterdir())
    DiskStore(tmp_path).c.close()
    assert main(["verify", str(tmp_path)]) != 0
    assert "events: OK" not in capsys.readouterr().out


def test_cli_reports_unreadable_database(tmp_path, capsys):
    from diskcache.core import DBNAME
    (tmp_path / DBNAME).write_bytes(b"invalid database")
    assert main(["verify", str(tmp_path)]) == 1
    assert "verification failed" in capsys.readouterr().out


def test_cli_finds_gaps_and_malformed_records(trace, tmp_path, capsys):
    for missing in (0, 8):
        path = tmp_path / str(missing)
        disk = DiskStore(path)
        seed(disk, trace, missing)
        disk.c.close()
        assert main(["verify", str(path)]) != 0
        assert f"event {missing}" in capsys.readouterr().out
    del trace[1]["coord"]["addr"]
    disk = DiskStore(tmp_path)
    seed(disk, trace)
    disk.c.close()
    assert main(["verify", str(tmp_path)]) != 0
    assert "event 1" in capsys.readouterr().out


def test_cli_checks_published_extent(trace, tmp_path, capsys):
    disk = DiskStore(tmp_path)
    seed(disk, trace)
    disk.c.close()
    args = ["verify", str(tmp_path)]
    expected = ["--expect-count", str(len(trace)), "--expect-tip", events.link(trace)]
    assert main(args + expected) == 0
    assert main(args + ["--expect-tip", "0" * 64]) != 0
    disk = DiskStore(tmp_path)
    disk.c.delete("C|" + str(len(trace) - 1))
    disk.c.close()
    assert main(args) == 0  # still a valid prefix in its own right
    capsys.readouterr()
    assert main(args + expected[2:]) != 0
    assert main(args + expected) != 0
    assert "events: OK" not in capsys.readouterr().out


def test_redis_gap_across_batches(trace, monkeypatch):
    client = fakeredis.FakeRedis()
    store = RedisStore(client=client, record="test[*]", batch=2)
    other = RedisStore(client=client, record="testx", batch=2)
    seed(other, trace)
    store.put_note("work", True)
    monkeypatch.setattr("ztes.config.open_store", lambda cfg: store)
    args = ["verify", "--redis", "redis://unused"]
    assert main(args) != 0
    seed(store, trace, 8)
    assert main(args) != 0
    assert store.put_if_absent(8, trace[8])
    assert main(args) == 0


def test_readers_and_producer_cannot_modify_an_admitted_event(trace):
    store = MemoryStore()
    seed(store, trace)
    trace[1]["payload"]["version"] = 99
    first = read(store)
    assert first[1]["payload"]["version"] == 1
    with pytest.raises(TypeError):
        first[-1]["payload"].clear()
    for event in (store.get(1), first[1], list(first)[1], first[:2][1]):
        try:
            event["payload"]["version"] = 99
        except TypeError:
            pass
        assert read(store)[1]["payload"]["version"] == 1
        assert store.again().get(1)["payload"]["version"] == 1
    assert not verify(read(store))
