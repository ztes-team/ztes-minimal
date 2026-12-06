# Helper functions shared by the specifications of the llm-organize system.
# A specification receives a copy of the helpers it uses, so its recorded form stays self-contained.

def text_of(n):
    """The decimal digits of an integer, as text."""
    if n == 0:
        return "0"
    s = ""
    m = abs(n)
    for _ in range(40):
        if m == 0:
            break
        s = "0123456789"[m % 10] + s
        m = m // 10
    return ("-" + s) if n < 0 else s


def json_of(x):
    """A list of integers as JSON text."""
    return "[" + ", ".join([text_of(y) for y in x]) + "]"


def json_of2(x):
    """A list of lists of integers as JSON text."""
    return "[" + ", ".join([json_of(y) for y in x]) + "]"


def number(digits):
    """The integer written by a string of decimal digits."""
    value = 0
    for ch in digits:
        value = value * 10 + "0123456789".index(ch)
    return value


def parse_list(text, start):
    """The last list of integers written in brackets in the text from position start on; [] if none."""
    found = []
    for i in range(start, len(text)):
        if text[i] != "[":
            continue
        j = text.find("]", i)
        if j < 0:
            break
        parts = [p.strip() for p in text[i + 1:j].split(",")]
        if len(parts) > 0 and all(p.isdigit() for p in parts):
            found = [number(p) for p in parts]
    return found


def parse_lists(text):
    """Every list of integers written in brackets in the text, in order; inside a list of lists, the
    inner lists."""
    found = []
    for i in range(len(text)):
        if text[i] != "[":
            continue
        j = text.find("]", i)
        if j < 0:
            break
        parts = [p.strip() for p in text[i + 1:j].split(",")]
        if len(parts) > 0 and all(p.isdigit() for p in parts):
            found.append([number(p) for p in parts])
    return found


def parse_walk(text):
    """The last list of integers written in brackets in the text, e.g. "[0, 3, 1]"; [] if none.
    The last one, because a model may show a draft before its answer."""
    return parse_list(text, 0)


def evaluate(walk, D, A, B, PAIRS):
    """[feasible, length, reason] of the closed tour that follows the walk from city 0: every city
    once, every pair [p, q] with p before q, service started within every window [A, B] (waiting
    allowed), back at city 0 by B[0]."""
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


def construct(D, A, B, PAIRS):
    """A tour built greedily: from the last city, go to the city whose service can start earliest
    (its window still open, its predecessors in PAIRS visited), ties by the earlier deadline."""
    n = len(D)
    walk = [0]
    t = 0
    for _ in range(n - 1):
        best = None
        for c in range(1, n):
            if c in walk or not all(p[0] in walk for p in PAIRS if p[1] == c):
                continue
            s = max(t + D[walk[-1]][c], A[c])
            key = [s if s <= B[c] else 1000000000, B[c], c]
            if best is None or key < best[0]:
                best = [key, c, s]
        walk = walk + [best[1]]
        t = best[2]
    return walk


def neighbours(w):
    """The tours one move away: a block of 1 to 3 cities moved elsewhere, or a stretch reversed;
    city 0 stays first. In a fixed order, so that the first best move is the same everywhere."""
    n = len(w)
    out = []
    for i in range(1, n):
        for k in [1, 2, 3]:
            if i + k > n:
                break
            seg = w[i:i + k]
            rest = w[:i] + w[i + k:]
            for j in range(1, len(rest) + 1):
                if j != i:
                    out.append(rest[:j] + seg + rest[j:])
    for i in range(1, n - 1):
        for j in range(i + 1, n):
            out.append(w[:i] + w[i:j + 1][::-1] + w[j + 1:])
    return out


def improving(w, D, A, B, PAIRS):
    """[walk, length] of the shortest feasible neighbour of w that is shorter than w (the first in
    the fixed order among equals); [] if w is a local optimum."""
    here = evaluate(w, D, A, B, PAIRS)[1]
    best = []
    for v in neighbours(w):
        e = evaluate(v, D, A, B, PAIRS)
        if e[0] and e[1] < here and (best == [] or e[1] < best[1]):
            best = [v, e[1]]
    return best


def latest(w, D, B):
    """Latest service start at each position of the tour w such that the rest of the tour, from that
    position on, can still meet every window and the return (waiting allowed)."""
    n = len(w)
    late = [0 for _ in range(n)]
    nxt = B[0]
    for k in range(n):
        i = n - 1 - k
        c = w[i]
        late[i] = min(B[c], nxt - D[c][w[(i + 1) % n]])
        nxt = late[i]
    return late


def starts(w, D, A):
    """Service start at each position of the tour w (waiting allowed)."""
    t = 0
    out = [0]
    for i in range(1, len(w)):
        t = max(t + D[w[i - 1]][w[i]], A[w[i]])
        out = out + [t]
    return out


def splice(base, p, order):
    """The tour base with the cities at positions p, p+1, … replaced by `order`."""
    return base[:p] + order + base[p + len(order):]


def instance_text(D, A, B, PAIRS):
    """The data of the instance as JSON text."""
    return "{\"D\": " + json_of2(D) + ", \"A\": " + json_of(A) + ", \"B\": " + json_of(B) + ", \"PAIRS\": " + json_of2(PAIRS) + "}"


def static_prefix(SYSTEM, D, A, B, PAIRS):
    """The system message shared by every call of the model on this instance: the rules and the whole
    instance. It is the same in every call, so the provider can read it from its cache."""
    n = len(D)
    return SYSTEM + " There are " + text_of(n) + " cities, numbered 0 to " + text_of(n - 1) + ". Data: " \
        + instance_text(D, A, B, PAIRS)


def message(prefix, user, effort, tokens, key):
    """One input of the model: the shared prefix as the system message, the task last."""
    return {"messages": [{"role": "system", "content": prefix}, {"role": "user", "content": user}],
            "temperature": "1", "max_tokens": tokens, "reasoning_effort": effort, "cache_key": key}


def guided(order, D, A, B, PAIRS):
    """A tour built from a suggested order of the cities: at each step the first city of the order
    that is not yet visited, whose predecessors in PAIRS are visited and whose window is still open;
    if there is none, the city whose service can start earliest (as construct)."""
    n = len(D)
    walk = [0]
    t = 0
    for _ in range(n - 1):
        pick = -1
        for c in order:
            if c != 0 and c not in walk and all(p[0] in walk for p in PAIRS if p[1] == c) \
                    and max(t + D[walk[-1]][c], A[c]) <= B[c]:
                pick = c
                break
        if pick < 0:
            best = None
            for c in range(1, n):
                if c in walk or not all(p[0] in walk for p in PAIRS if p[1] == c):
                    continue
                s = max(t + D[walk[-1]][c], A[c])
                key = [s if s <= B[c] else 1000000000, B[c], c]
                if best is None or key < best[0]:
                    best = [key, c]
            pick = best[1]
        t = max(t + D[walk[-1]][pick], A[pick])
        walk = walk + [pick]
    return walk


def descend(w, D, A, B, PAIRS):
    """Local search to the end: best improving moves until none is left (at most 300)."""
    cur = w
    for _ in range(300):
        m = improving(cur, D, A, B, PAIRS)
        if m == []:
            break
        cur = m[0]
    return cur


def feasible_partial(v, D, A, B, PAIRS):
    """Does the partial tour v (from city 0, some cities missing) meet every window, the pairs among its
    cities and the return to city 0?"""
    pos = {v[i]: i for i in range(len(v))}
    for pair in PAIRS:
        if pair[0] in pos and pair[1] in pos and pos[pair[0]] > pos[pair[1]]:
            return False
    t = 0
    for i in range(len(v)):
        a = v[i]
        b = v[(i + 1) % len(v)]
        t = max(t + D[a][b], A[b])
        if t > B[b]:
            return False
    return True


def partial_length(v, D):
    """Length of the closed partial tour v."""
    return sum([D[v[i]][v[(i + 1) % len(v)]] for i in range(len(v))])


def reinsert(base, out, D, A, B, PAIRS):
    """base without the cities of out, then each city of out put back where the tour gets least longer
    and stays feasible, in three orders (by deadline, by earliest start, as given); the shortest
    feasible result after local search, or [] if no order puts them all back feasibly."""
    rest = [c for c in base if c not in out]
    orders = [[x[1] for x in sorted([[B[c], c] for c in out])], [x[1] for x in sorted([[A[c], c] for c in out])], out]
    best = []
    for order in orders:
        w = rest
        ok = True
        for c in order:
            cand = []
            for i in range(1, len(w) + 1):
                v = w[:i] + [c] + w[i:]
                if feasible_partial(v, D, A, B, PAIRS):
                    cand.append([partial_length(v, D), i])
            if cand == []:
                ok = False
                break
            i = sorted(cand)[0][1]
            w = w[:i] + [c] + w[i:]
        if ok:
            w = descend(w, D, A, B, PAIRS)
            e = evaluate(w, D, A, B, PAIRS)
            if e[0] and (best == [] or e[1] < best[1]):
                best = [w, e[1]]
    return best


def frame_request(prefix, FRAME, FRAME_EFFORT, key):
    """The one deep call at the start: the model studies the instance and gives an order of visit."""
    return message(prefix, FRAME, FRAME_EFFORT, 32000, key)


def frame_verdict(ans, n):
    """The order the frame answer gives, and whether it is an order of all cities from city 0."""
    order = parse_walk(ans["output"]["content"])
    ok = len(order) == n and sorted(order) == [c for c in range(n)] and order[0] == 0
    return {"call": ans["call"], "order": order, "valid": ok,
            "reason": "" if ok else "not an order of the cities 0 to " + text_of(n - 1) + " starting with 0"}


def diagnose_request(prefix, stall, tried, DIAGNOSE, R, K, MODES, DIAG_EFFORT, D, A, B, key):
    """At a stall: the stuck tour, with the service start, the latest start that keeps the rest feasible
    and the waiting time at each of its cities, and what earlier diagnoses gave; the model names at most
    R cities to take out and put back, as one set or, when K > 1, as K different sets. When MODES is not
    empty, the request names one of them as the place to look first, the next one after each repair, so
    that the diagnoses turn to different principles instead of repeating one."""
    w = stall["walk"]
    n = len(w)
    st = starts(w, D, A)
    late = latest(w, D, B)
    rows = []
    t = 0
    for i in range(1, n):
        arrive = t + D[w[i - 1]][w[i]]
        rows.append("city " + text_of(w[i]) + " [start " + text_of(st[i]) + ", latest " + text_of(late[i])
                    + ", wait " + text_of(max(0, A[w[i]] - arrive)) + "]")
        t = st[i]
    past = "; ".join(["taking out " + json_of(x["sets"][j]) + " gave " + (text_of(x["lengths"][j]) if x["lengths"][j] > 0 else "no feasible tour")
                      for x in tried for j in range(len(x["sets"]))])
    mode = (" Look first at " + MODES[len(tried) % len(MODES)]) if len(MODES) > 0 else ""
    user = DIAGNOSE.replace("{R}", text_of(R)).replace("{K}", text_of(K)) + mode \
        + " The stuck tour, of length " + text_of(stall["length"]) + ": " + json_of(w) \
        + ". Along it: " + ", ".join(rows) + ". Back at city 0 by " + text_of(B[0]) + "." \
        + (" Earlier, never name these sets again: " + past + "." if past else "")
    m = message(prefix, user, DIAG_EFFORT, 16000, key)
    m["task"] = {"stall": w, "length": stall["length"]}
    return m


def tried_at(stall, repairs, diagnoses):
    """The earlier repairs of this stuck tour (those whose diagnosis was asked at it)."""
    return [r for r in repairs for d in diagnoses if d["call"] == r["call"] and d["input"]["task"]["stall"] == stall]


def memo_of(stall, repairs, diagnoses):
    """The sets already taken out of this stuck tour by earlier repairs, each sorted: a set named
    again at the same tour is a known outcome and is not repaired twice."""
    return [sorted(x) for r in repairs for d in diagnoses
            if d["call"] == r["call"] and d["input"]["task"]["stall"] == stall for x in r["sets"]]


def repair_verdict(ans, R, K, memo, D, A, B, PAIRS):
    """The sets the diagnosis names (the last K lists of its answer; each 1 to R different cities,
    without city 0), those not in memo taken out of the stuck tour and put back (reinsert); the
    shortest tour they give and whether it is shorter than the stuck one. sets and lengths: each set
    repaired and its length (-1: not all put back feasibly); known: sets named that memo already holds."""
    stall = {"walk": ans["input"]["task"]["stall"], "length": ans["input"]["task"]["length"]}
    lists = parse_lists(ans["output"]["content"])
    lists = lists[max(0, len(lists) - K):]
    n = len(D)
    sets = []
    lengths = []
    known = 0
    best = []
    for out in lists:
        if len(out) == 0 or len(out) > R or 0 in out or len(set(out)) != len(out) or any([c >= n for c in out]):
            continue
        if sorted(out) in memo or sorted(out) in [sorted(x) for x in sets]:
            known += 1
            continue
        r = reinsert(stall["walk"], out, D, A, B, PAIRS)
        sets.append(out)
        lengths.append(r[1] if r != [] else -1)
        if r != [] and (best == [] or r[1] < best[1]):
            best = [r[0], r[1], out]
    if best != []:
        return {"call": ans["call"], "out": best[2], "walk": best[0], "length": best[1], "improved": best[1] < stall["length"],
                "reason": "", "sets": sets, "lengths": lengths, "known": known}
    reason = "the cities could not all be put back feasibly" if len(sets) > 0 else (
        "every set named was already tried at this tour" if known > 0 else
        "a list of 1 to " + text_of(R) + " different cities, without city 0")
    return {"call": ans["call"], "out": lists[-1] if len(lists) > 0 else [], "walk": [], "length": -1, "improved": False,
            "reason": reason, "sets": sets, "lengths": lengths, "known": known}
