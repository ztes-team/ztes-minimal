# Helper functions shared by the specifications of the quantum-sat system.
# A specification receives a copy of the helpers it uses, so its recorded form stays self-contained.
#
# Variables are numbered 1 … N, a clause is a list of non-zero integers (v true, -v false), and an
# assignment is a bit string "q_{N-1} … q_0" as the quantum service returns it: variable v is
# qubit v - 1, true when its bit is "1".

def text_of(n):
    """The decimal digits of a non-negative integer, as text."""
    if n == 0:
        return "0"
    s = ""
    m = n
    for _ in range(40):
        if m == 0:
            break
        s = "0123456789"[m % 10] + s
        m = m // 10
    return s


def ratio_text(f):
    """A rational as text, "p/q" or "p" (with a sign if negative), as the quantum service reads it."""
    sign = "-" if f < 0 else ""
    num = abs(f.numerator)
    if f.denominator == 1:
        return sign + text_of(num)
    return sign + text_of(num) + "/" + text_of(f.denominator)


def is_true(bits, v, N):
    """Whether variable v is true in the bit string."""
    return bits[N - v] == "1"


def unsat_count(bits, CLAUSES, N):
    """The number of clauses that the assignment written by the bit string leaves unsatisfied."""
    k = 0
    for c in CLAUSES:
        if not any([is_true(bits, abs(l), N) == (l > 0) for l in c]):
            k += 1
    return k


def phase_terms(CLAUSES):
    """The cost "number of unsatisfied clauses" as a sum of Z products, w/8 · Z_S per term [S, w],
    up to a constant: a 3-clause is unsatisfied when its three literals are false, and the indicator
    of a false literal ±v is (1 ± Z_v)/2, so the clause contributes (1/8)·Π(1 ± Z) over every subset
    of its literals. Terms on the same qubits are added; terms with weight 0 are dropped."""
    terms = []
    for c in CLAUSES:
        L = len(c)
        for mask in range(1, 2 ** L):
            qs = sorted([abs(c[j]) - 1 for j in range(L) if (mask >> j) & 1])
            w = 1
            for j in range(L):
                if (mask >> j) & 1 and c[j] < 0:
                    w = -w
            found = [t for t in terms if t[0] == qs]
            if found:
                found[0][1] += w
            else:
                terms.append([qs, w])
    return sorted([t for t in terms if t[1] != 0])


def circuit(N, CLAUSES, layers):
    """The gate list of a QAOA circuit: H on every qubit, then for each layer [γ, β] (rationals as
    text, in units of π) the phase exp(-iγπ·cost) and the mixer exp(-iβπ·ΣX). With no layers the
    circuit is H on every qubit: every assignment equally likely, the control."""
    gates = [{"gate": "h", "qubits": [q]} for q in range(N)]
    terms = phase_terms(CLAUSES)
    for layer in layers:
        g = Fraction(layer[0])
        b = Fraction(layer[1])
        for t in terms:
            gates.append({"gate": "rzn", "qubits": t[0], "angle": ratio_text(g * t[1] / 4)})
        for q in range(N):
            gates.append({"gate": "rx", "qubits": [q], "angle": ratio_text(2 * b)})
    return gates


def sample_request(asked, checks, CALLS, N, CLAUSES, PLAN, SHOTS, SEED):
    """The input of the quantum service for call asked + 1: the circuit of PLAN[asked], measured SHOTS
    times. None (⊥) after CALLS answers, and while the last answer has no verdict yet."""
    if asked >= CALLS or len(checks) < asked:
        return None
    return {"qubits": N, "gates": circuit(N, CLAUSES, PLAN[asked]["layers"]), "shots": SHOTS,
            "seed": SEED + asked}


def tally(counts, CLAUSES, N):
    """[shots, satisfying shots, mean number of unsatisfied clauses (a rational), the bit string with
    the fewest unsatisfied clauses (the most frequent, then the smallest, among equals), its number]."""
    shots = 0
    sat = 0
    total = 0
    best = ""
    best_u = len(CLAUSES) + 1
    best_n = 0
    for c in counts:
        u = unsat_count(c["bits"], CLAUSES, N)
        shots += c["count"]
        total += u * c["count"]
        if u == 0:
            sat += c["count"]
        if u < best_u or (u == best_u and c["count"] > best_n):
            best, best_u, best_n = c["bits"], u, c["count"]
    mean = Fraction(total, shots) if shots > 0 else Fraction(0)
    return [shots, sat, mean, best, best_u]


def verdict(ans, PLAN, CLAUSES, N, SHOTS):
    """The verdict on one answer: what it sampled, counted against the clauses."""
    t = tally(ans["output"]["counts"], CLAUSES, N)
    ok = t[0] == SHOTS and all([len(c["bits"]) == N for c in ans["output"]["counts"]])
    return {"call": ans["call"], "circuit": PLAN[ans["call"] - 1]["name"], "complete": ok, "shots": t[0],
            "satisfying": t[1], "mean_unsat": ratio_text(t[2]), "best_bits": t[3], "best_unsat": t[4]}


def assignment(bits, N):
    """The assignment written by a bit string, as a list of literals 1 … N."""
    return [v if is_true(bits, v, N) else -v for v in range(1, N + 1)]


def first_model(answers, checks, CLAUSES, N):
    """The most frequent satisfying bit string of the first answer whose verdict found one, or None."""
    calls = sorted([c["call"] for c in checks if c["satisfying"] > 0 and c["complete"]])
    if not calls:
        return None
    ans = [a for a in answers if a["call"] == calls[0]][0]
    best = None
    for c in ans["output"]["counts"]:
        if unsat_count(c["bits"], CLAUSES, N) == 0 and (best is None or c["count"] > best["count"]):
            best = c
    return {"call": calls[0], "bits": best["bits"], "assignment": assignment(best["bits"], N)}
