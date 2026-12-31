"""Equal readings and distinct source addresses. See PROJECTION.md."""
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
if __name__ == "__main__":
    sys.path.insert(0, str(HERE.parents[2]))

from ztes.model import judge  # noqa: E402
from ztes.model.epistemic import bind, project  # noqa: E402
from ztes.model.view import Record  # noqa: E402
from ztes.substrate.lookups import load  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.system.system import System  # noqa: E402

SCHEDULES = (("beta", "gamma", "target", "beta"),
             ("beta", "beta", "target", "gamma"))


class Observation(NamedTuple):
    latest: dict
    count: int
    verdict: bool
    address: tuple
    position: int


def observe(root, schedule, readings):
    """Replay the whole record, then examine only the prefix before target."""
    store = MemoryStore()
    z0 = System(str(root)).run(store, log=lambda *_: None, plan=[{"phase": 1}, {"phase": 2}])
    for label in schedule:
        status, _ = z0.execute(label)
        assert status == "admitted", (label, status)
    record = Record.of(read(store))
    errors = verify(record)
    assert not errors, errors
    j, = record.index.exec["target"][0]
    prefix = record[:j]
    target = record[j]
    criterion = load(prefix, target["coord"]["criterion"])
    context = project(prefix, criterion)
    assert context["done"] == 0 and target["payload"] == {"ok": True}
    verdict = judge(prefix, criterion, target["payload"])

    # The observer can also ask for count. It is not a new input to target.
    count = bind(prefix, "readings", readings)
    # Ground truth from the actual record, independently of the returned count.
    stream = record.index.exec["beta"][0]
    position = max(i for i in stream if i < j)
    address = ("beta", stream.index(position) + 1)
    assert record[position]["payload"] == context["latest"]
    assert count > 0 and stream[count - 1] == position
    return Observation(context["latest"], count, verdict, address, position)


def observations():
    """Use a private copy of the witness specifications for both schedules."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        shutil.copytree(HERE / "abstractions", root / "abstractions")
        spec = json.loads((HERE / "system.json").read_text(encoding="utf-8"))
        spec["constants"]["V"] = [7, 7]
        spec["expect"]["values"]["beta"] = [{"v": 7}, {"v": 7}]
        (root / "system.json").write_text(json.dumps(spec), encoding="utf-8")
        return [observe(root, s, spec["bindings"]["readings"]) for s in SCHEDULES]


def determines(rows, observation, goal):
    """A goal factors through an observation iff it is constant on each fibre."""
    return all(observation(x) != observation(y) or goal(x) == goal(y)
               for x in rows for y in rows)


def main():
    rows = observations()
    for schedule, row in zip(SCHEDULES, rows):
        print(" ".join(schedule), row)
    for label, projection, goal, expected in (
        ("last determines judgment", lambda r: r.latest, lambda r: r.verdict, True),
        ("last determines source address", lambda r: r.latest, lambda r: r.address, False),
        ("last and count determine source address", lambda r: (r.latest, r.count),
         lambda r: r.address, True),
    ):
        result = determines(rows, projection, goal)
        assert result == expected, label
        print(label, result)


if __name__ == "__main__":
    main()
