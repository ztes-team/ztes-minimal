"""The random 3-CNFs of quantum-sat-core (and of quantum-sat and quantum-sat-scale): distinct clauses
of three distinct variables, each negated with probability 1/2, from Python's random.Random(seed).

    python examples/quantum-sat-core/generate.py 7 60 252      # the clauses of the pinned instance
"""
import json
import random
import sys


def instance(seed, n, m):
    r = random.Random(seed)
    clauses = []
    while len(clauses) < m:
        vs = sorted(r.sample(range(n), 3))
        c = [v + 1 if r.random() < 0.5 else -(v + 1) for v in vs]
        if c not in clauses:
            clauses.append(c)
    return clauses


if __name__ == "__main__":
    print(json.dumps(instance(*map(int, sys.argv[1:4]))))
