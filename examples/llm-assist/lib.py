# Helper functions shared by the specifications of the llm-assist system.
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


def parse_walk(text):
    """The last list of integers written in brackets in the text, e.g. "[0, 3, 1]"; [] if none.
    The last one, because a model may show a draft before its answer."""
    found = []
    for i in range(len(text)):
        if text[i] != "[":
            continue
        j = text.find("]", i)
        if j < 0:
            break
        parts = [p.strip() for p in text[i + 1:j].split(",")]
        if len(parts) > 0 and all(p.isdigit() for p in parts):
            found = [number(p) for p in parts]
    return found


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


def last_verdict(asked, checks):
    """The sentence about the previous answer, from its verdict; "" for the first call."""
    if asked == 0:
        return ""
    last = [c for c in checks if c["call"] == asked][0]
    if last["feasible"] and last["improved"]:
        return " Your previous answer was accepted: it gave a feasible tour of length " + text_of(last["length"]) + "."
    if last["feasible"]:
        return " Your previous answer gave a feasible tour of length " + text_of(last["length"]) + ", which is not shorter than the best."
    return " Your previous answer was refused: " + last["reason"] + "."


def stalled(asked, checks, STALL):
    """Have the last STALL answers all failed to improve the best? (Then the model is not asked again.)"""
    if asked < STALL:
        return False
    recent = [c for c in checks if c["call"] > asked - STALL]
    return len(recent) == STALL and not any([c["improved"] for c in recent])


def removal_order(w, D):
    """The positions 1 … n-1 of the tour w, by what removing the city there saves in travel, most first
    (ties by position)."""
    n = len(w)
    gains = [[D[w[i]][w[(i + 1) % n]] + D[w[i - 1]][w[i]] - D[w[i - 1]][w[(i + 1) % n]], i] for i in range(1, n)]
    return [g[1] for g in sorted([[-g[0], g[1]] for g in gains])]


def request(ARM, asked, checks, best, CALLS, STALL, K, R, SYSTEM, WHOLE, SEGMENT, RUIN, EFFORT_TOKENS, D, A, B, PAIRS):
    """The input of the language model for call asked + 1, or None (⊥).

    L  (the model alone): the whole instance, the best tour so far and the verdict on the last answer.
    ZW (ZTES, then the model on the whole): as L, but only when ZTES's local search is stuck at the best.
    ZS (ZTES, then the model on a segment): when stuck, only K consecutive cities of the best tour, with
       the time the segment starts and the latest time its end may be served. The segment moves along
       the tour from call to call.
    ZR (ZTES, then the model on a ruined tour): when stuck, R cities are taken out of the best tour (those
       whose removal saves most, a different group at each call) and the model is asked to put them back:
       it gets the rest of the tour with the earliest and latest service time at each of its cities, and
       only the travel times from and to the removed cities.
    Z  (ZTES alone): never.
    In every arm the model is not asked again after STALL answers in a row that did not improve the best.
    The field "task" says how the answer is read; the adapter sends only messages, temperature and
    max_tokens, and the whole input is recorded."""
    if ARM == "Z" or asked >= CALLS or len(checks) < asked or stalled(asked, checks, STALL):
        return None
    if ARM != "L":
        if best["walk"] == [] or improving(best["walk"], D, A, B, PAIRS) != []:
            return None
    n = len(D)
    head = "Request " + text_of(asked + 1) + " of at most " + text_of(CALLS) + ". "
    tail = last_verdict(asked, checks)
    if ARM == "L" or ARM == "ZW":
        user = head + "There are " + text_of(n) + " cities, numbered 0 to " + text_of(n - 1) + ". " + WHOLE \
            + " Data: " + instance_text(D, A, B, PAIRS)
        if best["walk"] != []:
            user = user + " The best feasible tour found so far is " + json_of(best["walk"]) + ", of length " \
                + text_of(best["length"]) + "; give a shorter feasible tour."
        user = user + tail
        task = {"kind": "whole", "best": best["length"]}
    elif ARM == "ZR":
        w = best["walk"]
        order = removal_order(w, D)
        start = (asked * (R // 2 + 1)) % max(1, len(order) - R + 1)
        out = sorted([w[i] for i in order[start:start + R]])
        rest = [c for c in w if c not in out]
        st = starts(rest, D, A)
        late = latest(rest, D, B)
        timing = ", ".join(["city " + text_of(rest[i]) + " [" + text_of(st[i]) + ", " + text_of(late[i]) + "]"
                            for i in range(1, len(rest))])
        rows = "; ".join(["from " + text_of(c) + ": " + json_of(D[c]) for c in out])
        cols = "; ".join(["to " + text_of(c) + ": " + json_of([D[x][c] for x in range(n)]) for c in out])
        win = ", ".join(["city " + text_of(c) + " [" + text_of(A[c]) + ", " + text_of(B[c]) + "]" for c in out])
        pairs = [q for q in PAIRS if q[0] in out or q[1] in out]
        user = head + "There are " + text_of(n) + " cities, numbered 0 to " + text_of(n - 1) + ". " + RUIN \
            + " Removed cities: " + json_of(out) + ". The rest of the tour: " + json_of(rest) \
            + ". At each city of the rest, [service start, latest service start that keeps the rest of the tour feasible]: " \
            + timing + ". Must be back at city 0 by " + text_of(B[0]) + ". Travel times from each removed city to cities 0 to " \
            + text_of(n - 1) + ": " + rows + ". Travel times to each removed city from cities 0 to " + text_of(n - 1) + ": " + cols \
            + ". Windows of the removed cities: " + win + ". Pairs [p, q] (p before q) that involve them: " + json_of2(pairs) \
            + ". The full tour before the removal had length " + text_of(best["length"]) + "; give a full feasible tour shorter than that." + tail
        task = {"kind": "ruin", "removed": out, "best": best["length"]}
    else:
        w = best["walk"]
        p = 1 + (asked * 5) % (n - K)
        seg = w[p:p + K]
        prev = w[p - 1]
        after = w[(p + K) % n]
        st = starts(w, D, A)
        late = latest(w, D, B)
        cities = [prev] + seg + [after]
        sub = [[D[a][b] for b in cities] for a in cities]
        win = [[A[c], B[c]] for c in seg]
        inner = [q for q in PAIRS if q[0] in seg and q[1] in seg]
        user = head + SEGMENT + " Start: city " + text_of(prev) + " at time " + text_of(st[p - 1]) \
            + ". Cities to order: " + json_of(seg) + ". End: city " + text_of(after) \
            + ", which must be reached and served no later than time " + text_of(late[(p + K) % n] if p + K < n else B[0]) \
            + ". Travel times, rows and columns in the order " + json_of(cities) + ": " + json_of2(sub) \
            + ". Windows [earliest, latest] of the cities to order, in the order given: " + json_of2(win) \
            + ". Pairs [p, q] (p before q) among them: " + json_of2(inner) + ". The current order " + json_of(seg) \
            + " takes " + text_of(sum([sub[i][i + 1] for i in range(K + 1)])) + "; give a shorter feasible order." + tail
        task = {"kind": "segment", "base": w, "p": p, "k": K, "best": best["length"]}
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "temperature": "7/10", "max_tokens": EFFORT_TOKENS, "task": task}


def verdict(ans, D, A, B, PAIRS):
    """The verdict on an answer: the tour it gives (the segment spliced into its base tour, or the
    whole tour it writes), whether that tour is feasible and shorter than the best when it was asked,
    and if not, why."""
    task = ans["input"]["task"]
    walk = parse_walk(ans["output"]["content"])
    if task["kind"] == "segment":
        seg = task["base"][task["p"]:task["p"] + task["k"]]
        if sorted(walk) != sorted(seg):
            return {"call": ans["call"], "walk": walk, "feasible": False, "length": -1, "improved": False,
                    "reason": "the order must contain exactly the cities " + json_of(sorted(seg)) + ", each once"}
        walk = splice(task["base"], task["p"], walk)
    e = evaluate(walk, D, A, B, PAIRS)
    return {"call": ans["call"], "walk": walk, "feasible": e[0], "length": e[1],
            "improved": e[0] and e[1] < task["best"], "reason": e[2]}
