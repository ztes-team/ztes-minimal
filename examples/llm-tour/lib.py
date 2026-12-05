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


def evaluate(walk, D, A, B, PAIRS):
    """[feasible, length] of the closed tour that follows the walk from city 0: every city once,
    every pair [p, q] with p before q, service started within every window [A, B] (waiting
    allowed), back at city 0 by B[0]. An infeasible walk gives [False, -1]."""
    n = len(D)
    if sorted(walk) != [c for c in range(n)] or walk[0] != 0:
        return [False, -1]
    pos = {walk[i]: i for i in range(n)}
    for pair in PAIRS:
        if pos[pair[0]] > pos[pair[1]]:
            return [False, -1]
    t = 0
    length = 0
    for i in range(n):
        a = walk[i]
        b = walk[(i + 1) % n]
        length += D[a][b]
        t = max(t + D[a][b], A[b])
        if t > B[b]:
            return [False, -1]
    return [True, length]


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


def request(asked, checks, CALLS, SYSTEM, REQUEST):
    """The input of the language model for call asked + 1 (OpenAI-compatible chat): the request,
    numbered, with the best feasible tour among the verdicts, if any, as the tour to improve.
    None (⊥) while fewer verdicts than answers are recorded."""
    if len(checks) < asked:
        return None
    best = None
    for c in checks:
        if c["feasible"] and (best is None or c["length"] < best["length"]):
            best = c
    user = "Request " + text_of(asked + 1) + " of " + text_of(CALLS) + ". " + REQUEST
    if best is not None:
        user = user + " The best feasible tour found so far is " + walk_text(best["walk"]) + ", of length " \
            + text_of(best["length"]) + "; give a shorter feasible tour if there is one."
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "temperature": "7/10", "max_tokens": 200}
