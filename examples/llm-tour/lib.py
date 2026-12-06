# Helper functions shared by the specifications of the llm-tour system.
# A specification receives a copy of the helpers it uses, so its recorded form stays self-contained.

def number(digits):
    """The integer written by a string of decimal digits."""
    value = 0
    for ch in digits:
        value = value * 10 + "0123456789".index(ch)
    return value


def parse_walk(text):
    """The first list of integers written in brackets in the text, e.g. "[0, 3, 1]"; [] if none.
    Whatever the model wrote around it is ignored, and nothing is guessed."""
    for i in range(len(text)):
        if text[i] != "[":
            continue
        j = text.find("]", i)
        if j < 0:
            break
        parts = [p.strip() for p in text[i + 1:j].split(",")]
        if all(p.isdigit() for p in parts):
            return [number(p) for p in parts]
    return []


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


def request(asked, checks, CALLS, SYSTEM, REQUEST):
    """The input of the language model for call asked + 1 (OpenAI-compatible chat): the request,
    numbered, with the verdict on the previous answer and the best feasible tour so far, both read
    from the verdicts in the record. None (⊥) while fewer verdicts than answers are recorded."""
    if len(checks) < asked:
        return None
    best = None
    for c in checks:
        if c["feasible"] and (best is None or c["length"] < best["length"]):
            best = c
    user = "Request " + text_of(asked + 1) + " of " + text_of(CALLS) + ". " + REQUEST
    if asked > 0:
        last = [c for c in checks if c["call"] == asked][0]
        if last["feasible"]:
            user = user + " Your previous answer " + walk_text(last["walk"]) + " is feasible, of length " \
                + text_of(last["length"]) + "."
        else:
            user = user + " Your previous answer " + walk_text(last["walk"]) + " is infeasible: " + last["reason"] + "."
    if best is not None:
        user = user + " The best feasible tour found so far is " + walk_text(best["walk"]) + ", of length " \
            + text_of(best["length"]) + "; give a shorter feasible tour if there is one."
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "temperature": "7/10", "max_tokens": 4000}
