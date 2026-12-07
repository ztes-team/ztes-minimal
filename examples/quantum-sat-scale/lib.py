# Helper functions shared by the specifications of the quantum-sat-scale system.
# A specification receives a copy of the helpers it uses, so its recorded form stays self-contained.
#
# The helpers of quantum-sat, and a batch: one call of the service carries every circuit of a job.
# Variables are numbered 1 … n, a clause is a list of non-zero integers (v true, -v false), and an
# assignment is a bit string "q_{n-1} … q_0": variable v is qubit v - 1, true when its bit is "1".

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


def assignment(bits, N):
    """The assignment written by a bit string, as a list of literals 1 … N."""
    return [v if is_true(bits, v, N) else -v for v in range(1, N + 1)]


def batch_request(asked, checks, CALLS, INSTANCES, JOBS, SHOTS, SEED):
    """The input of the quantum service for call asked + 1: every circuit of JOBS[asked] in one batch,
    each measured SHOTS times, with the options of the job. None (⊥) after CALLS answers, and while
    the last answer has no verdict yet."""
    if asked >= CALLS or len(checks) < asked:
        return None
    job = JOBS[asked]
    batch = []
    for c in job["circuits"]:
        inst = INSTANCES[c["instance"]]
        layers = inst["layers"] if c["circuit"] == "qaoa" else []
        batch.append({"qubits": inst["n"], "gates": circuit(inst["n"], inst["clauses"], layers)})
    return {"batch": batch, "shots": SHOTS, "seed": SEED + 100 * asked, "options": job["options"]}


def batch_verdict(ans, INSTANCES, JOBS, SHOTS):
    """The verdict on one answer: for every circuit of its job, what it sampled, counted against the
    clauses of its instance. complete: every circuit has SHOTS shots of n bits."""
    job = JOBS[ans["call"] - 1]
    results = ans["output"]["results"]
    rows = []
    complete = len(results) == len(job["circuits"])
    for j in range(len(job["circuits"])):
        c = job["circuits"][j]
        inst = INSTANCES[c["instance"]]
        counts = results[j]["counts"] if j < len(results) else []
        t = tally(counts, inst["clauses"], inst["n"])
        ok = t[0] == SHOTS and all([len(x["bits"]) == inst["n"] for x in counts])
        complete = complete and ok
        rows.append({"instance": c["instance"], "n": inst["n"], "circuit": c["circuit"], "shots": t[0],
                     "satisfying": t[1], "mean_unsat": ratio_text(t[2]), "best_unsat": t[4]})
    return {"call": ans["call"], "job": job["name"], "complete": complete, "rows": rows}


def next_model(answers, checks, models, INSTANCES, JOBS):
    """For the first instance without a recorded model, the most frequent satisfying sample of the
    first complete answer that holds one, or None."""
    done = [m["instance"] for m in models]
    for i in range(len(INSTANCES)):
        if i in done:
            continue
        inst = INSTANCES[i]
        for ch in sorted([c["call"] for c in checks if c["complete"]]):
            ans = [a for a in answers if a["call"] == ch][0]
            circuits = JOBS[ch - 1]["circuits"]
            for j in range(len(circuits)):
                if circuits[j]["instance"] != i:
                    continue
                best = None
                for x in ans["output"]["results"][j]["counts"]:
                    if unsat_count(x["bits"], inst["clauses"], inst["n"]) == 0 and (best is None or x["count"] > best["count"]):
                        best = x
                if best is not None:
                    return {"instance": i, "n": inst["n"], "call": ch, "circuit": j, "bits": best["bits"],
                            "assignment": assignment(best["bits"], inst["n"])}
    return None
