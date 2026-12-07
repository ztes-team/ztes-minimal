# Helper functions shared by the specifications of the gpu-tour system.
# A specification receives a copy of the helpers it uses, so its recorded form stays self-contained.
#
# The criterion of llm-tour (evaluate) judges every tour the GPU solver proposes.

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


def walk_text(walk):
    """A walk written as a JSON list, e.g. "[0, 3, 1]"."""
    return "[" + ", ".join([text_of(c) for c in walk]) + "]"


def evaluate(walk, D, A, B, PAIRS):
    """[feasible, length, reason] of the closed tour that follows the walk from city 0: every city
    once, every pair [p, q] with p before q, service started within every window [A, B] (waiting
    allowed), back at city 0 by B[0]. An infeasible walk gives [False, -1, the first reason found];
    a feasible one [True, length, ""]."""
    n = len(D)
    if len(walk) == 0:
        return [False, -1, "no tour was given"]
    if len(walk) == n + 1 and walk[0] == 0 and walk[n] == 0 and sorted(walk[:n]) == [c for c in range(n)]:
        return [False, -1, "the list returns to city 0 at the end: write each city once, without the return to city 0"]
    if walk[0] != 0:
        return [False, -1, "the list must start with city 0"]
    for c in walk:
        if c >= n:
            return [False, -1, "there is no city " + text_of(c) + "; the cities are 0 to " + text_of(n - 1)]
    for c in range(n):
        k = len([x for x in walk if x == c])
        if k > 1:
            return [False, -1, "city " + text_of(c) + " appears " + text_of(k) + " times; each city is visited once"]
        if k == 0:
            return [False, -1, "city " + text_of(c) + " is missing"]
    pos = {walk[i]: i for i in range(n)}
    for pair in PAIRS:
        if pos[pair[0]] > pos[pair[1]]:
            return [False, -1, "city " + text_of(pair[1]) + " is visited before city " + text_of(pair[0])]
    t = 0
    length = 0
    for i in range(n):
        a = walk[i]
        b = walk[(i + 1) % n]
        length += D[a][b]
        t = max(t + D[a][b], A[b])
        if t > B[b]:
            if b == 0:
                return [False, -1, "it is back at city 0 at time " + text_of(t) + ", after " + text_of(B[0])]
            return [False, -1, "it reaches city " + text_of(b) + " at time " + text_of(t)
                    + ", after its window closes at " + text_of(B[b])]
    return [True, length, ""]


def solve_request(asked, INSTANCE, TIME_LIMIT, PERMS):
    """The input of the GPU service: the instance, the time limit and the numberings, once."""
    if asked > 0:
        return None
    return {"instance": INSTANCE, "time_limit": TIME_LIMIT, "perms": PERMS}


def verdict(ans, INSTANCE):
    """Every proposed tour judged by the criterion: [perm, feasible, length, reason] in the order of
    the numberings, and the perm of the shortest feasible tour (the first among equals), or -1."""
    rows = []
    best = [-1, 0]
    for r in ans["output"]["results"]:
        v = evaluate(r["walk"], INSTANCE["D"], INSTANCE["A"], INSTANCE["B"], INSTANCE["PAIRS"])
        rows.append([r["perm"], v[0], v[1], v[2]])
        if v[0] and (best[0] < 0 or v[1] < best[1]):
            best = [r["perm"], v[1]]
    return {"tours": rows, "best_perm": best[0], "best_length": best[1] if best[0] >= 0 else -1}


def best_tour(answers, checks):
    """The shortest feasible tour proposed, as judged; None if no tour was feasible."""
    if len(checks) == 0 or checks[0]["best_perm"] < 0:
        return None
    p = checks[0]["best_perm"]
    r = [x for x in answers[0]["output"]["results"] if x["perm"] == p][0]
    return {"perm": p, "walk": r["walk"], "length": checks[0]["best_length"]}
