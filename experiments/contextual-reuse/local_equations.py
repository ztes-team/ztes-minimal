"""Finite diagnostic for the local equations of Proposition B′.
Standard-library only, Python 3.12. No repository required.
"""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import argparse

BITS = (0, 1)
OUTCOMES = ("Pending", "Done(0)", "Done(1)")


def tables(values, width):
    return tuple(product(values, repeat=width))


def audit():
    # Reference order A,B,Z. Target order B,A,Z with Z reading A alone.
    # These are observations at a single fixed invocation.
    reference = tuple(product(BITS, tables(BITS, 2), tables(OUTCOMES, 4)))
    target = tuple(product(BITS, tables(BITS, 2), tables(OUTCOMES, 2)))
    counts = Counter()
    witnesses = {}
    for a, g, h in reference:
        b = g[a]
        z = h[2*a+b]
        for bp, k, m in target:
            ap = k[bp]
            zp = m[ap]
            # Check each equation on the REFERENCE outputs at the new predecessors.
            tests = {"B": bp == b, "A": k[b] == a, "Z": m[a] == z}
            missing = [j for j, ok in tests.items() if not ok]
            counts["all_pairs"] += 1
            if not missing:
                counts["locally_certified"] += 1
                if (a, b, z) != (ap, bp, zp):
                    raise AssertionError("local preservation")
            elif z == zp:
                counts["uncertified_equal_terminal"] += 1
            else:
                counts["uncertified_distinct_terminal"] += 1
                if len(missing) == 1 and z == "Pending" and zp == "Done(1)":
                    witnesses.setdefault(missing[0], {
                        "reference_A": a, "reference_B_of_A": g,
                        "reference_Z_of_AB": h, "target_B": bp,
                        "target_A_of_B": k, "target_Z_of_A": m,
                        "local_equations": tests, "reference_output": [a, b, z],
                        "target_output": [ap, bp, zp]})
    if set(witnesses) != {"A", "B", "Z"}:
        raise AssertionError("missing witness for an omitted port")
    if counts["locally_certified"] != len(reference)*2*3:
        raise AssertionError("wrong number of certificates")
    return {"reference_graphs": len(reference), "target_graphs": len(target),
            "counts": counts, "only_one_equation_fails": witnesses}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    raw = json.dumps(audit(), indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(raw, encoding="utf-8", newline="\n")
    else:
        print(raw, end="")
