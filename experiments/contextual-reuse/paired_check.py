"""A fixed-specification, paired test of the OEE contextual-reuse statement.
Python 3.12+, project dependencies. Use a trusted local ztes-minimal checkout.
This script does not write to the checkout. It runs experiments in memory.
"""
import argparse
import itertools
import json
from collections import Counter
from contextlib import ExitStack
from copy import deepcopy
from pathlib import Path
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True


def require(statement, detail):
    if not statement:
        raise AssertionError(detail)


def equal_count(xs):
    return len({json.dumps(x, sort_keys=True) for x in xs})


def check_keys():
    # Four contexts, Boolean-valued reference and keys with three possible labels.
    contexts = range(4)
    stable = unstable = bad_fills = 0
    for key in itertools.product(range(3), repeat=4):
        attained = sorted(set(key))
        tables = [dict(zip(attained, y)) for y in itertools.product((0, 1), repeat=len(attained))]
        for f in itertools.product((0, 1), repeat=4):
            cond = all(key[i] != key[j] or f[i] == f[j] for i in contexts for j in contexts)
            good = [t for t in tables if all(t[key[i]] == f[i] for i in contexts)]
            require(len(good) == int(cond), (key, f))
            if cond:
                stable += 1
                bad_fills += len(tables) - len(good)
            else:
                unstable += 1
    return dict(factorable=stable, not_factorable=unstable, wrong_tables_on_good_keys=bad_fills)


def check_observation():
    # One prefix, two distinct contents. The same criterion and constructor on both sides.
    # Pending = None. An accepted extension stores enough information to recover the content.
    cases = Counter()
    for tau in itertools.product((False, True), repeat=2):
        def obs(w):
            return ("Pending",) if w is None else ("Done", w, tau[w])

        def ext(w):
            return () if w is None or not tau[w] else (("event", w),)
        for x, y in itertools.product((None, 0, 1), repeat=2):
            agree = ext(x) == ext(y)
            accept_x = x is not None and tau[x]
            accept_y = y is not None and tau[y]
            require(agree == ((not accept_x and not accept_y) or
                              (accept_x and accept_y and x == y)), "extension equivalence")
            require(obs(x) != obs(y) or agree, "strong preservation")
            cases["ordered_pairs"] += 1
            cases["equal_extension_distinct_observation"] += int(agree and obs(x) != obs(y))
            cases["same_admission_different_extension"] += int(accept_x == accept_y and not agree)
    return dict(cases)


def payments(root):
    sys.path.insert(0, str(root))
    from ztes.model import epistemic as ep
    from ztes.system.system import System
    from ztes.substrate.store import MemoryStore, read
    from ztes.substrate.replay import verify
    require(Path(ep.__file__).resolve().is_relative_to(root.resolve()), "wrong installation")
    folder = root / "examples" / "payment"
    names = dict(R="requests", F="fraud_check", O="override", T="transfer")
    schedule = "TORFTORFTOTRFOTO"
    where = "not x['passed']"

    def run(use_cache):
        store = MemoryStore()
        system = System(folder)
        engine = system.run(store, plan=[{"phase": 1}, {"phase": 2}], log=lambda *a: None)
        rows, costs, trace = [], Counter(), []
        base_expression = ep.expression

        def counted(source, *args, **kwargs):
            if source == where:
                costs["predicate_calls"] += 1
            return base_expression(source, *args, **kwargs)

        with ExitStack() as stack:
            stack.enter_context(patch.object(ep, "expression", side_effect=counted))
            if not use_cache:
                stack.enter_context(patch.object(ep, "_reads_only_x", return_value=False))
            for name in schedule:
                prior = list(read(store))
                status, w = engine.execute(names[name])
                after = list(read(store))
                require(after[:len(prior)] == prior and
                        len(after) == len(prior) + int(status == "admitted"), "append")
                rows.append(dict(step=len(rows) + 1, name=names[name], before=len(prior),
                                 outcome=status, content=deepcopy(w), after=len(after)))
                trace.append(deepcopy(after))
        require(not verify(trace[-1]), "replay")
        return rows, trace, costs["predicate_calls"]

    direct, first, cold = run(False)
    indexed, second, warm = run(True)
    require(direct == indexed and first == second, "paired histories")
    require(cold > warm > 0, "filter was not exercised")
    probes = [r for r in direct if r["name"] == "transfer"]
    done = [r for r in probes if r["outcome"] != "Not Yet"]
    require(equal_count([r["content"] for r in done]) == 1, "different proposals")
    require([r["step"] for r in done] == [5, 9, 11, 15], "completed calls")
    require(done[0]["content"] == {"from": "a", "to": "b", "amount": 50}, "payment")
    require(direct[9]["name"] == "override" and direct[9]["outcome"] == "admitted"
            and direct[9]["content"]["id"] == 2, "recorded authorization")
    require({r["outcome"] for r in done} == {"admitted", "false"}, "missing decision contrast")
    require(any(r["outcome"] == "Not Yet" for r in probes), "missing pending")
    require(sum(r["outcome"] == "admitted" for r in probes) == 2, "two admissions")
    # Shadow negative control. A cache of judgments by payload alone is never used to write events.
    first_verdict = done[0]["outcome"]
    wrong = [r["step"] for r in done if r["outcome"] != first_verdict]
    require(wrong == [9, 15], "insufficient verdict key")
    return dict(schedule=schedule, paired_attempts=len(direct), full_prefixes_equal=first == second,
                all_steps_equal=direct == indexed, both_replays_pass=True,
                predicate_calls={"direct": cold, "indexed": warm}, history_length=len(first[-1]),
                bad_verdict_cache_steps=wrong, paired_results=direct)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("checkout", nargs="?", type=Path, default=Path(__file__).resolve().parents[2])
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    result = dict(remark_A=check_keys(), fixed_prefix=check_observation(), payment=payments(args.checkout.resolve()))
    raw = json.dumps(result, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(raw, encoding="utf-8", newline="\n")
    else:
        print(raw, end="")


if __name__ == "__main__":
    main()
