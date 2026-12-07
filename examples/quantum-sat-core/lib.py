# Helper functions shared by the specifications of the quantum-sat-core system.
# A specification receives a copy of the helpers it uses, so its recorded form stays self-contained.
#
# Variables are numbered 1 … N, a clause is a list of non-zero integers (v true, -v false), and an
# assignment is a list of N bits: a[v - 1] is 1 when v is true. The core of a stall is a list of
# variables; a core assignment is a bit string "q_{k-1} … q_0" as the quantum service returns it,
# qubit j being the j-th variable of the core.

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


def holds(l, a):
    """Whether literal l is true under the assignment a."""
    return a[abs(l) - 1] == (1 if l > 0 else 0)


def unsat(clauses, a):
    """The indices of the clauses that a leaves unsatisfied."""
    return [i for i in range(len(clauses)) if not any([holds(l, a) for l in clauses[i]])]


def occurrences(clauses, N):
    """For every variable v, the indices of the clauses in which it occurs (index v - 1)."""
    occ = [[] for _ in range(N)]
    for i in range(len(clauses)):
        for l in clauses[i]:
            occ[abs(l) - 1].append(i)
    return occ


def lcg(s):
    """The next state of a Lehmer generator (multiplier 48271, modulus 2^31 - 1): the only source
    of choice in the walk, so every segment is a function of its inputs."""
    return (s * 48271) % 2147483647


def segment(clauses, N, a, s, K, NOISE):
    """K flips of WalkSAT from the assignment a with generator state s: pick an unsatisfied clause;
    with probability NOISE/100 flip one of its variables at random, otherwise the one whose flip
    leaves the fewest of its clauses unsatisfied. Returns [a, s, unsatisfied at the end, the
    fewest unsatisfied seen, the assignment that had them]."""
    a = [x for x in a]
    occ = occurrences(clauses, N)
    u = unsat(clauses, a)
    best = len(u)
    best_a = [x for x in a]
    for _ in range(K):
        if len(u) == 0:
            break
        s = lcg(s)
        c = clauses[u[s % len(u)]]
        s = lcg(s)
        if s % 100 < NOISE:
            s = lcg(s)
            v = abs(c[s % len(c)])
        else:
            v = 0
            fewest = len(clauses) + 1
            for l in c:
                w = abs(l)
                a[w - 1] = 1 - a[w - 1]
                broken = len([i for i in occ[w - 1] if not any([holds(x, a) for x in clauses[i]])])
                a[w - 1] = 1 - a[w - 1]
                if broken < fewest:
                    fewest = broken
                    v = w
        a[v - 1] = 1 - a[v - 1]
        u = unsat(clauses, a)
        if len(u) < best:
            best = len(u)
            best_a = [x for x in a]
    return [a, s, len(u), best, best_a]


def all_clauses(CLAUSES, cores):
    """The clauses of the formula and every clause learned at a stall, in the order learned."""
    out = [c for c in CLAUSES]
    for e in cores:
        if len(e["learned"]) > 0:
            out.append(e["learned"])
    return out


def start_of(walks, cores, N, SEED):
    """Where the next segment starts: the end of the last segment, or the assignment a stall
    resolved to, if the last stall came after it; all false at the beginning."""
    if len(walks) == 0:
        return [[0 for _ in range(N)], SEED]
    last = walks[len(walks) - 1]
    after = [e for e in cores if e["segment"] == last["segment"]]
    if len(after) > 0:
        return [after[0]["after"], last["state"]]
    return [last["bits"], last["state"]]


def stalled(walks, stalls, STALL):
    """Whether the walk has gone STALL segments without improving the fewest unsatisfied clauses
    seen since the start or the last stall."""
    since = [w for w in walks if len(stalls) == 0 or w["segment"] > stalls[len(stalls) - 1]["segment"]]
    if len(since) <= STALL:
        return False
    before = min([w["best"] for w in since[:len(since) - STALL]])
    return min([w["best"] for w in since[len(since) - STALL:]]) >= before


def core_of(clauses, a, CORE):
    """The core of a stall: the variables of the unsatisfied clauses, then, ring by ring, the
    variables that share most clauses with the core so far (the smaller first among equals), up
    to CORE variables, sorted."""
    vs = []
    for i in unsat(clauses, a):
        for l in clauses[i]:
            if abs(l) not in vs and len(vs) < CORE:
                vs.append(abs(l))
    for _ in range(3):
        counts = {}
        for c in clauses:
            if any([abs(l) in vs for l in c]):
                for l in c:
                    if abs(l) not in vs:
                        counts[abs(l)] = counts.get(abs(l), 0) + 1
        ranked = sorted([[0 - counts[v], v] for v in counts])
        for r in ranked:
            if len(vs) < CORE:
                vs.append(r[1])
    return sorted(vs)


def reduced(clauses, a, core):
    """The clauses that touch the core, with the variables outside it fixed as in a: a clause
    with a true fixed literal is dropped, false fixed literals are removed, and core variable
    core[j] is renamed j + 1. Returns [reduced clauses, the fixed literals that were removed (false
    under a)]. If no assignment of the core satisfies the reduced clauses, one of those literals is
    true in every model: their disjunction is a clause implied by the formula."""
    out = []
    boundary = []
    for c in clauses:
        if not any([abs(l) in core for l in c]):
            continue
        if any([abs(l) not in core and holds(l, a) for l in c]):
            continue
        r = []
        for l in c:
            if abs(l) in core:
                j = len([v for v in core if v < abs(l)]) + 1
                r.append(j if l > 0 else 0 - j)
            elif l not in boundary:
                boundary.append(l)
        out.append(r)
    return [out, sorted(boundary, key=abs)]


def phase_terms(clauses):
    """The number of unsatisfied clauses as a sum of Z products, w/2^L · Z_S per term [S, w] of a
    clause of L literals, up to a constant; terms on the same qubits are added."""
    terms = []
    for c in clauses:
        L = len(c)
        for mask in range(1, 2 ** L):
            qs = sorted([abs(c[j]) - 1 for j in range(L) if (mask >> j) & 1])
            w = Fraction(1, 2 ** L)
            for j in range(L):
                if (mask >> j) & 1 and c[j] < 0:
                    w = 0 - w
            found = [t for t in terms if t[0] == qs]
            if found:
                found[0][1] = found[0][1] + w
            else:
                terms.append([qs, w])
    return sorted([t for t in terms if t[1] != 0])


def circuit(k, clauses, layers):
    """QAOA on k qubits for the reduced clauses: H on every qubit, then for each layer [γ, β]
    (in units of π) exp(-iγπ·cost) and exp(-iβπ·ΣX). No layers: H only, the uniform control."""
    gates = [{"gate": "h", "qubits": [q]} for q in range(k)]
    terms = phase_terms(clauses)
    for layer in layers:
        g = Fraction(layer[0])
        b = Fraction(layer[1])
        for t in terms:
            gates.append({"gate": "rzn", "qubits": t[0], "angle": ratio_text(2 * g * t[1])})
        for q in range(k):
            gates.append({"gate": "rx", "qubits": [q], "angle": ratio_text(2 * b)})
    return gates


def with_core(a, core, bits):
    """The assignment a with the core set by a bit string "q_{k-1} … q_0"."""
    b = [x for x in a]
    k = len(core)
    for j in range(k):
        b[core[j] - 1] = 1 if bits[k - 1 - j] == "1" else 0
    return b


def core_bits(a, core):
    """The bit string of the core under a."""
    k = len(core)
    return "".join(["1" if a[core[k - 1 - j] - 1] == 1 else "0" for j in range(k)])


def sample_request(stall, CIRCUITS, SHOTS, SEED):
    """The batch for one stall: one circuit per entry of CIRCUITS on the encoded clauses of its core,
    QAOA with the layers of the entry, or H only (the uniform control) when it has none."""
    k = len(stall["core"])
    return {"batch": [{"qubits": k, "gates": circuit(k, stall["encoded"], c["layers"])} for c in CIRCUITS],
            "shots": SHOTS, "seed": SEED + 1000 * stall["stall"], "options": {}}


def best_sample(counts, clauses, a, core):
    """The sampled core assignment that leaves fewest clauses unsatisfied in the whole formula (the
    most frequent, then the smallest bit string, among equals): [bits, unsatisfied, how often]."""
    best = ["", len(clauses) + 1, 0]
    for x in counts:
        u = len(unsat(clauses, with_core(a, core, x["bits"])))
        if u < best[1] or (u == best[1] and x["count"] > best[2]):
            best = [x["bits"], u, x["count"]]
    return best


def exact_core(clauses, a, core):
    """Every assignment of the core, in order: [the fewest reduced clauses left unsatisfied, the
    first core bit string that reaches it]. A reduced clause is unsatisfied by x exactly when the
    bits of its variables in x equal its false pattern, so each of the 2^k assignments is checked
    with one mask per clause."""
    rc = reduced(clauses, a, core)[0]
    k = len(core)
    masks = []
    for c in rc:
        m = 0
        v = 0
        for l in c:
            m = m | (1 << (abs(l) - 1))
            if l < 0:
                v = v | (1 << (abs(l) - 1))
        masks.append([m, v])
    best = [len(rc) + 1, 0]
    for x in range(2 ** k):
        u = len([1 for mv in masks if (x & mv[0]) == mv[1]])
        if u < best[0]:
            best = [u, x]
            if u == 0:
                break
    bits = "".join(["1" if (best[1] >> (k - 1 - j)) & 1 else "0" for j in range(k)])
    return [best[0], bits]


def stall_due(walks, stalls, STALL, STALLS):
    """Whether a stall is to be recorded at the last segment."""
    if len(walks) == 0 or len(stalls) >= STALLS or walks[len(walks) - 1]["unsat"] == 0:
        return False
    last = walks[len(walks) - 1]["segment"]
    if any([s["segment"] == last for s in stalls]):
        return False
    return stalled(walks, stalls, STALL)


def walk_due(walks, stalls, resolves, STALL, STALLS, SEGS):
    """Whether the next segment may be walked: not solved, fewer than SEGS segments, every stall
    resolved, and no stall due at the last segment (STALL segments without improvement while fewer
    than STALLS stalls are recorded)."""
    if len(walks) >= SEGS or len(resolves) < len(stalls):
        return False
    if len(walks) > 0 and walks[len(walks) - 1]["unsat"] == 0:
        return False
    return not stall_due(walks, stalls, STALL, STALLS)


def next_segment(walks, resolves, CLAUSES, N, K, NOISE, SEED):
    """The next segment of the walk, on the formula and every clause learned so far."""
    st = start_of(walks, resolves, N, SEED)
    r = segment(all_clauses(CLAUSES, resolves), N, st[0], st[1], K, NOISE)
    return {"segment": len(walks), "bits": r[0], "state": r[1], "unsat": r[2], "best": r[3]}


def next_stall(walks, stalls, resolves, CLAUSES, CORE):
    """The stall at the last segment: its core, the reduced clauses (learned ones included), from
    which the enumeration proves the minimum and the boundary gives the learned clause, and the
    reduced clauses of the formula alone, which the circuit encodes: a learned clause inside the
    core would add a phase term for every subset of its core literals, and the criterion judges
    every sample against all clauses anyway."""
    w = walks[len(walks) - 1]
    clauses = all_clauses(CLAUSES, resolves)
    core = core_of(clauses, w["bits"], CORE)
    rc = reduced(clauses, w["bits"], core)
    return {"stall": len(stalls), "segment": w["segment"], "unsat": w["unsat"], "core": core,
            "reduced": rc[0], "boundary": rc[1], "encoded": reduced(CLAUSES, w["bits"], core)[0]}


def stall_check(ans, stalls, walks, resolves, CLAUSES, CIRCUITS):
    """The verdict on the samples of one stall: for each circuit, by name, the best sample
    [bits, unsatisfied clauses of the whole formula, how often sampled]."""
    st = stalls[ans["call"] - 1]
    a = [w for w in walks if w["segment"] == st["segment"]][0]["bits"]
    clauses = all_clauses(CLAUSES, [r for r in resolves if r["stall"] < st["stall"]])
    res = ans["output"]["results"]
    return {"stall": st["stall"],
            "samples": [[CIRCUITS[i]["name"]] + best_sample(res[i]["counts"], clauses, a, st["core"])
                        for i in range(len(CIRCUITS))]}


def resolution(chk, stalls, walks, resolves, CLAUSES, ARM, LEARN):
    """What a stall resolves to. The exact minimum over the core; if it leaves a reduced clause
    unsatisfied and LEARN is set, the disjunction of the boundary literals is learned (implied by the
    formula). The
    proposal of ARM (the name of a circuit, "exact" or "none") is applied if it leaves fewer clauses
    unsatisfied than the stall; otherwise the walk goes on from where it stalled."""
    st = stalls[chk["stall"]]
    a = [w for w in walks if w["segment"] == st["segment"]][0]["bits"]
    clauses = all_clauses(CLAUSES, [r for r in resolves if r["stall"] < st["stall"]])
    ex = exact_core(clauses, a, st["core"])
    exact_unsat = len(unsat(clauses, with_core(a, st["core"], ex[1])))
    learned = st["boundary"] if ex[0] > 0 and LEARN else []
    pick = ["", st["unsat"] + 1]
    named = [x for x in chk["samples"] if x[0] == ARM]
    if len(named) > 0:
        pick = [named[0][1], named[0][2]]
    if ARM == "exact":
        pick = [ex[1], exact_unsat]
    applied = pick[1] < st["unsat"]
    after = with_core(a, st["core"], pick[0]) if applied else a
    return {"stall": st["stall"], "segment": st["segment"], "touch_min": ex[0], "exact_bits": ex[1],
            "exact_unsat": exact_unsat, "learned": learned, "arm": ARM, "applied": applied,
            "after": after}
