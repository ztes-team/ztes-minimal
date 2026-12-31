"""A sufficient view for several release criteria. See README.md and §8.7."""
import argparse
import json
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RESULTS = HERE / "results.json"
sys.path.insert(0, str(ROOT))

from ztes.model import judge, realize  # noqa: E402
from ztes.substrate.lookups import active, load  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore  # noqa: E402
from ztes.system.authoring import read_directory  # noqa: E402
from ztes.system.system import System  # noqa: E402

# Independent domain table in local order. L and R denote report events.
LEFT = [(2, True), (2, False), (1, True)]
RIGHT = [(1, True), (2, False), (2, True)]
POLICIES = ("both", "left", "right")


def check(condition, detail):
    if not condition:
        raise AssertionError(detail)


def inspection():
    definition = read_directory(ROOT / "examples" / "inspection")
    specs = definition["specifications"]
    for version, side in ((2, "a"), (3, "b")):
        specs[f"release/criterion.v{version}"] = {
            "inputs": specs["release/criterion.v1"]["inputs"],
            "body": {"result": "k == 0 and a['grade'] > 0 and b['grade'] > 0 and "
                               f"{side}['clear'] and w['grade'] == min(a['grade'], b['grade'])"},
        }
    return System.from_dict(definition)


def report_words(i, j):
    for left in combinations(range(i + j), i):
        yield "".join("L" if n in left else "R" for n in range(i + j))


def revise(z0, system, version):
    spec = system.specs[f"release/criterion.v{version}"]
    check(z0.admit_criterion(spec) == "admitted", ("registration", version))



def b_image(report):
    """B accepts a well-typed Report of grade 1 or 2. Its content is this pair."""
    m, clear = report["grade"], report["clear"]
    check(type(m) is int and m in (1, 2) and type(clear) is bool, report)
    return m, clear


def match(C, system, version):
    """Match a first attempt in this study under the requested criterion.

    The caller fixes the channel specifications and release realization.
    """
    tau = load(C, active(C, "release", "criterion"))
    check(tau == system.specs[f"release/criterion.v{version}"], "version mismatch")
    recent = {}
    for e in C:
        if e["coord"]["kind"] == "exec":
            name = e["coord"]["abstraction"]
            check(name in ("left", "right"), "earlier release")
            recent[name] = e
    if len(recent) < 2:
        return None, ()
    a, b = (b_image(recent[side]["payload"]) for side in ("left", "right"))
    m = min(a[0], b[0])
    # A single required withholding certifies that every grade fails at this cut.
    if (version in (1, 2) and not a[1]) or (version in (1, 3) and not b[1]):
        return m, ()
    return m, (m,)


def analogy(system):
    """Two distinct admitted reports at cut (1, 3) with equal B-images."""
    _, _, z0 = first_attempt(system, "LRRR", 1)
    C = z0.prefix()
    left, right = C[7], C[10]
    check((left["coord"]["abstraction"], right["coord"]["abstraction"]) == ("left", "right"),
          "different report streams")
    check(b_image(left["payload"]) == b_image(right["payload"]) == (2, True), "B-images")
    initial = C[:7]
    for side, grade in (("left", 1), ("right", 2)):
        other = {"grade": grade, "clear": True}
        tau = load(initial, active(initial, side, "criterion"))
        check(b_image(other) == (grade, True) and not judge(initial, tau, other), ("strict", side))
    return {"word": "LRRR", "positions": [7, 10], "B_image": [2, True]}


def first_attempt(system, word, version):
    """Build a fresh record. Append revisions after the reports, before release."""
    z0 = system.run(MemoryStore(), log=lambda *a: None, plan=[{"phase": 1}, {"phase": 2}])
    for side in word:
        check(z0.execute("left" if side == "L" else "right")[0] == "admitted", word)
    for v in range(2, version + 1):
        revise(z0, system, v)
    C = z0.prefix()
    ontology = load(C, active(C, "release", "ontology"))
    criterion = load(C, active(C, "release", "criterion"))
    check((ontology["version"], criterion["version"]) == (1, version), (word, version))
    y = realize(C, ontology)
    # Offline probes. A pending attempt itself skips judgment.
    yes = tuple(w for w in (-1, 0, 1, 2, 3) if judge(C, criterion, {"grade": w}))
    m = y["grade"] if y is not None else None
    check((m, yes) == match(C, system, version), ("match", word, version))
    status, value = z0.execute("release")
    expected = "Not Yet" if m is None else ("admitted" if m in yes else "false")
    check((status, value) == (expected, y), (word, version, status, value))
    check(len(z0.prefix()) == len(C) + int(status == "admitted"), (word, version))
    check(not verify(z0.prefix()), ("replay", word, version))
    return (m, yes), status, z0


def historical_control(system):
    """Evaluate the later rule on the original report cut with zero prior releases."""
    _, status, z0 = first_attempt(system, "LRR", 2)
    check(status == "admitted", "v2 should admit at (1, 2)")
    before = z0.prefix()
    revise(z0, system, 3)
    after = z0.prefix()
    check(not verify(after) and not verify(after, judgments_only=True), "historical replay")
    event = before[-1]
    C = after[:event["coord"]["n"]]
    old = load(after, event["coord"]["criterion"])
    new = load(after, active(after, "release", "criterion"))
    check((old["version"], new["version"]) == (2, 3), "criterion versions")
    payload = event["payload"]
    original = judge(C, old, payload)
    alternative = judge(C, new, payload)
    check(original and not alternative, "substitution of v3 for v2")
    return {"cut": [1, 2], "grade": payload["grade"], "v2": original,
            "v3_on_original_inputs": alternative, "both_replay_modes_passed": True}


def study():
    system = inspection()
    outcomes = [Counter() for _ in POLICIES]
    profiles = Counter()
    rows = {}
    for i, j in product(range(4), repeat=2):
        if i and j:
            a, left = LEFT[i - 1]
            b, right = RIGHT[j - 1]
            m, bits = min(a, b), (left and right, left, right)
            key = str(m) + "".join("T" if x else "F" for x in (left, right))
        else:
            m, bits, key = None, (False,) * 3, "missing"
        for word in report_words(i, j):
            profiles[key] += 1
            row = []
            for n, bit in enumerate(bits):
                answer, status, _ = first_attempt(system, word, n + 1)
                check(answer == (m, (m,) if bit else ()), (word, n + 1, answer))
                outcomes[n][status] += 1
                row.append(answer)
            check(rows.setdefault((i, j), row) == row, ("interleaving", word))

    # Witnesses for each split and for failure of refinement in reverse.
    a, b, c = rows[1, 2], rows[2, 3], rows[2, 2]
    check(a[0] == b[0] and a[1] != b[1], "first split")
    check(b[:2] == c[:2] and b[2] != c[2], "second split")
    d, e = rows[1, 1], rows[3, 2]
    check(d[1] == e[1] and d[0] != e[0], "v2 alone loses v1")
    separate = [len({row[n] for row in rows.values()}) for n in range(3)]
    joint = [len({tuple(row[:k]) for row in rows.values()}) for k in (1, 2, 3)]
    check((len(rows), sum(profiles.values())) == (16, 69), "family size")
    check((separate, joint) == ([5, 5, 5], [5, 7, 8]), "partitions")
    return {"cuts": len(rows), "report_words": sum(profiles.values()),
            "multiplicity_by_minimum_and_clearances": dict(profiles),
            "outcomes": dict(zip(POLICIES, outcomes)),
            "policy_order": list(POLICIES), "single_classes": separate,
            "cumulative_classes": joint,
            "analogy": analogy(system), "historical_control": historical_control(system)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare with the archived results")
    args = parser.parse_args()
    result = study()
    if args.check:
        check(result == json.loads(RESULTS.read_text(encoding="utf8")), "results differ")
        print("Verified 69 report words under three criteria and the historical control.")
    else:
        RESULTS.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf8", newline="\n")
        print(f"Wrote {RESULTS.name}")


if __name__ == "__main__":
    main()
