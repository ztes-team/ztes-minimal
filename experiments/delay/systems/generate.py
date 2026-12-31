"""Write the systems of study X32 (../DESIGN.md §4). Run from this directory: python generate.py"""
import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from small import count, every, spec, system as write  # noqa: E402

system = partial(write, study="X32")


# ---- Part D: one account that holds 1, two abstractions that want it -------------------------------------------

W = {"Withdrawal": {"record": {"amount": "integer"}}}
OPEN = {"Withdrawal": {"record": {"amount": "integer", "seen": "integer"}}}


def latest(me, other):
    return {"ontology.v1": spec("[ω] withdraw 1, once", ["k"], "{'amount': 1} if k == 0 else None", returns="Withdrawal"),
            "criterion.v1": spec(f"[τ] once, and no withdrawal of {other} in the record", ["k", f"n_{other}"],
                                 f"k == 0 and n_{other} == 0 and w['amount'] == 1", candidate="Withdrawal")}


system("withdrawal-latest", "Two withdrawals from one account, each judged on the latest state", W,
       {**count("p"), **count("q")}, {"p": latest("p", "q"), "q": latest("q", "p")},
       {"events": 6, "values": {"p": [{"amount": 1}], "q": []}}, """
The account holds 1. `p` and `q` each want to withdraw 1, and each is admitted when no withdrawal of the other
is in the record. The judgment reads the state of the record as it is when the event is judged. Over one record
exactly one of them is admitted. On two copies that have not met both can be.
""")


def named(me, other):
    return {"ontology.v1": spec(f"[ω] withdraw 1, once; name how many withdrawals of {other} are read", ["k", f"n_{other}"],
                                f"{{'amount': 1, 'seen': n_{other}}} if k == 0 else None", returns="Withdrawal"),
            "criterion.v1": spec(f"[τ] once; the withdrawals of {other} it names are recorded, and it names none",
                                 ["k", f"n_{other}"], f"k == 0 and w['amount'] == 1 and w['seen'] <= n_{other} and w['seen'] == 0",
                                 candidate="Withdrawal")}


system("withdrawal-open", "Two withdrawals from one account, each naming what it has read", OPEN,
       {**count("p"), **count("q")}, {"p": named("p", "q"), "q": named("q", "p")},
       {"events": 6, "values": {"p": [{"amount": 1, "seen": 0}], "q": []}}, """
The same rule as in [`withdrawal-latest`](../withdrawal-latest/DESIGN.md), but a withdrawal states in `seen` how many
withdrawals of the other it has read, and the criterion judges that number. The judgment stays true when the
other withdrawal arrives. If both record zero, both orders pass the criterion checks. On the second
prefix, however, a fresh realization would report one. The system has no joint balance constraint.
""")

HOLDS = {"HOLDS": 1}
entry = {"Request": {"record": {"amount": "integer"}}, "Entry": {"record": {"who": "text"}}, **W}
request = {"ontology.v1": spec("[ω] one request", ["k"], "{'amount': 1} if k == 0 else None", returns="Request"),
           "criterion.v1": spec("[τ] one request of 1", ["k"], "k == 0 and w['amount'] == 1", candidate="Request")}


def paid(me):
    return {"ontology.v1": spec("[ω] withdraw 1 once the account has entered the request among the first HOLDS",
                                ["k", "all_account"], "{'amount': 1} if k == 0 and covered else None", returns="Withdrawal",
                                covered=f"any(e['who'] == '{me}' for e in all_account[:HOLDS])"),
            "criterion.v1": spec("[τ] once, for a request among the first HOLDS entries of the account", ["k", "all_account"],
                                 "k == 0 and w['amount'] == 1 and covered", candidate="Withdrawal",
                                 covered=f"any(e['who'] == '{me}' for e in all_account[:HOLDS])")}


system("withdrawal-account", "The account as an abstraction: its stream orders the requests", entry,
       {**count("request_p"), **count("request_q"), **every("account", "Entry")},
       {"request_p": request, "request_q": request,
        "account": {
            "ontology.v1": spec("[ω] the next request that is not entered yet", ["n_request_p", "n_request_q", "all_account"],
                                "{'who': open[0]} if len(open) > 0 else None", returns="Entry",
                                open="[a for a, n in [['p', n_request_p], ['q', n_request_q]] if n > 0 and all(e['who'] != a for e in all_account)]"),
            "criterion.v1": spec("[τ] a recorded request, entered once", ["n_request_p", "n_request_q", "all_account"],
                                 "stated and all(e['who'] != w['who'] for e in all_account)", candidate="Entry",
                                 stated="(w['who'] == 'p' and n_request_p > 0) or (w['who'] == 'q' and n_request_q > 0)")},
        "p": paid("p"), "q": paid("q")},
       {"events": 16, "values": {"account": [{"who": "p"}, {"who": "q"}], "p": [{"amount": 1}], "q": []},
        "any_schedule": {"note": "both requests are entered; the first entry decides which withdrawal is admitted",
                         "values": {"request_p": [{"amount": 1}], "request_q": [{"amount": 1}]}}}, """
Specification (1) of the account. The resource is the abstraction `account`, and its state is its stream: the
requests in the order in which it has entered them. A withdrawal is admitted when its request is among the first
HOLDS entries. Which request comes first depends on what reaches `account` first; it is a fact of the record from
then on, and every later delay leaves it as it is.

`account` is the only abstraction whose next event is not determined by its inputs, so it has one writer.
""", constants=HOLDS)

claim = {"ontology.v1": spec("[ω] one entry: a claim or a pass", ["k"], "{'wants': WANTS} if k == 0 else None", returns="Claim"),
         "criterion.v1": spec("[τ] one entry", ["k"], "k == 0 and w['wants'] == WANTS", candidate="Claim")}


def agreed(me):
    ctx = ["k", "all_claim_p", "all_claim_q"]
    body = dict(ready="len(all_claim_p) > 0 and len(all_claim_q) > 0",
                claims="[a for a, c in [['p', all_claim_p], ['q', all_claim_q]] if len(c) > 0 and c[0]['wants']]")
    return {"ontology.v1": spec("[ω] withdraw 1 when both entries are recorded and the rule names this claim", ctx,
                                f"{{'amount': 1}} if k == 0 and ready and '{me}' in claims[:HOLDS] else None", returns="Withdrawal", **body),
            "criterion.v1": spec("[τ] once, when both entries are recorded and the claim is among the first HOLDS in the order p, q",
                                 ctx, f"k == 0 and w['amount'] == 1 and ready and '{me}' in claims[:HOLDS]",
                                 candidate="Withdrawal", **body)}


def with_wants(files, wants):
    return {f: {**x, "constants": {"WANTS": wants}} for f, x in files.items()}


AGREEMENT = """
Specification (2) of the account. The contenders are known. Each records one entry, a claim or a pass, and each
withdrawal waits for both entries and applies the same rule to them: the first HOLDS claims in the order p, q. The
decision is determined by its inputs, so it needs neither an order of arrival nor a single writer. Its price is
the wait for the slower entry: if one contender never answers, the other stays Pending and nothing wrong is admitted.
"""
for suffix, wp, wq, p_, q_, n in (("", True, True, [{"amount": 1}], [], 12), ("-pass", False, True, [], [{"amount": 1}], 12)):
    system("withdrawal-agreement" + suffix, "The account by a rule over recorded claims" + (", one of them a pass" if suffix else ""),
           {"Claim": {"record": {"wants": "boolean"}}, **W}, {**every("claim_p", "Claim"), **every("claim_q", "Claim")},
           {"claim_p": with_wants(claim, wp), "claim_q": with_wants(claim, wq), "p": agreed("p"), "q": agreed("q")},
           {"events": n, "values": {"p": p_, "q": q_}}, AGREEMENT, constants=HOLDS)
silent = {**with_wants(claim, True), "ontology.v1": spec("[ω] no entry, ever", ["k"], "None if k >= 0 else {'wants': True}", returns="Claim")}
system("withdrawal-agreement-silent", "The account by a rule over recorded claims, one of which never comes",
       {"Claim": {"record": {"wants": "boolean"}}, **W}, {**every("claim_p", "Claim"), **every("claim_q", "Claim")},
       {"claim_p": with_wants(claim, True), "claim_q": silent, "p": agreed("p"), "q": agreed("q")},
       {"events": 10, "values": {"p": [], "q": []}}, AGREEMENT, constants=HOLDS)

system("withdrawal-compensation", "The account kept by compensation", {**OPEN, "Refund": {"record": {"of": "text", "amount": "integer"}}},
       {**count("p"), **count("q")},
       {"p": named("p", "q"), "q": named("q", "p"),
        "refund": {"ontology.v1": spec("[ω] once both withdrawals are recorded, compensate the one of q", ["k", "n_p", "n_q"],
                                       "{'of': 'q', 'amount': 1} if k == 0 and n_p > 0 and n_q > 0 else None", returns="Refund"),
                   "criterion.v1": spec("[τ] once, both withdrawals are recorded, and the rule names q", ["k", "n_p", "n_q"],
                                        "k == 0 and n_p > 0 and n_q > 0 and w == {'of': 'q', 'amount': 1}", candidate="Refund")}},
       {"events": 8, "values": {"p": [{"amount": 1, "seen": 0}], "q": [], "refund": []},
        "any_schedule": {"note": "a compensation is recorded exactly when both withdrawals are"}}, """
Specification (3) of the account. The withdrawals are those of [`withdrawal-open`](../withdrawal-open/DESIGN.md), and
nobody waits. `refund` states the rule of the account: once both withdrawals are recorded, the one of `q` is
compensated. For fixed withdrawals the rule gives the same compensation under every delay. Some schedules
admit only one withdrawal and no refund. The record shows any temporary breach and its repair (§9.3).
""")


def account(first=None):
    """An account that enters at most HOLDS requests in its own stream. first: the account it takes over from."""
    me, ctx = "account_2" if first else "account_1", ["n_request_p", "n_request_q", "all_account_2" if first else "all_account_1"]
    seen, limit = "", ""
    if first:
        ctx.append(f"n_{first}")
        seen, limit = f", 'seen': n_{first}", f" and n_{first} == 0"
    stated = "((w['who'] == 'p' and n_request_p > 0) or (w['who'] == 'q' and n_request_q > 0))"
    note = f"; it has read no entry of {first} and names that" if first else ""
    return {"ontology.v1": spec(f"[ω] the first recorded request, once{note}", ctx,
                                f"{{'who': open[0]{seen}}} if len(open) > 0 and len(all_{me}) < HOLDS{limit} else None",
                                returns="Late" if first else "Entry", open="[a for a, n in [['p', n_request_p], ['q', n_request_q]] if n > 0]"),
            "criterion.v1": spec(f"[τ] a recorded request, at most HOLDS of them{note}", ctx,
                                 f"{stated} and len(all_{me}) < HOLDS" + (f" and w['seen'] <= n_{first} and w['seen'] == 0" if first else ""),
                                 candidate="Late" if first else "Entry")}


def through(me):
    """A withdrawal whose request one of the two accounts has entered."""
    ctx, covered = ["k", "all_account_1", "all_account_2"], f"any(e['who'] == '{me}' for e in all_account_1[:HOLDS]) or any(e['who'] == '{me}' for e in all_account_2[:HOLDS])"
    return {"ontology.v1": spec("[ω] withdraw 1 once an account has entered the request", ctx, "{'amount': 1} if k == 0 and covered else None",
                                returns="Withdrawal", covered=covered),
            "criterion.v1": spec("[τ] once, for a request that an account has entered", ctx, "k == 0 and w['amount'] == 1 and covered",
                                 candidate="Withdrawal", covered=covered)}


rule = ["k", "n_p", "n_q", "all_account_1"]
both = dict(ready="k == 0 and n_p > 0 and n_q > 0 and len(all_account_1) > 0", other="[a for a in ['p', 'q'] if len(all_account_1) > 0 and a != all_account_1[0]['who']]")
SUCCESSOR = """
The successor `account_2` has its own lineage (Corollary 13). It records the number of entries it has seen from
`account_1` and selects a request only if that number is zero. If both accounts select the same request, only
one withdrawal follows. The rule issues a refund exactly when both distinct withdrawals `p` and `q` are recorded.
It reverses the one that `account_1` did not select. Equal recorded choices and withdrawals give the same
compensation. Different deliveries may change those choices.
"""
silent_account = {**account(), "ontology.v1": spec("[ω] no entry, ever", ["n_request_p"], "None if n_request_p >= 0 else {'who': 'p'}", returns="Entry")}
for suffix, first, events, values in (("", account(), 19, {"account_1": [{"who": "p"}], "p": [{"amount": 1}]}), ("-stopped", silent_account, 19, {"account_1": [], "refund": []})):
    system("withdrawal-successor" + suffix, "An account whose worker is replaced" + (" and never writes" if suffix else " while it may still write"),
           {**entry, "Late": {"record": {"who": "text", "seen": "integer"}}, "Refund": {"record": {"of": "text", "amount": "integer"}}},
           {**count("request_p"), **count("request_q"), **count("account_1"), **every("account_1", "Entry"), **every("account_2", "Late"), **count("p"), **count("q")},
           {"request_p": request, "request_q": request, "account_1": first, "account_2": account("account_1"), "p": through("p"), "q": through("q"),
            "refund": {"ontology.v1": spec("[ω] once both withdrawals are recorded, compensate the one that account_1 has not entered", rule,
                                           "{'of': other[0], 'amount': 1} if ready else None", returns="Refund", **both),
                       "criterion.v1": spec("[τ] once, both withdrawals are recorded, and the rule names this one", rule,
                                            "ready and w == {'of': other[0], 'amount': 1}", candidate="Refund", **both)}},
           {"events": events, "values": values, "any_schedule": {"note": "a compensation is recorded exactly when both withdrawals are"}}, SUCCESSOR, constants=HOLDS)


# ---- Part C: a change of versions from another stream, and from the own stream ---------------------------------

NOTE = {"Approval": {"record": {"for": "text"}}}
CHANGE = {"Change": {"record": {"for": "text", "specifications": {"list": "specification"}}}, "Act": {"record": {"act": "integer"}}}


def authority_carrying(x):
    new = {"NEW": {"$specifications": [f"{x}/criterion.v2"]}}
    return {"ontology.v1": spec(f"[ω] once, version 2 of the criterion of {x}", ["k"],
                                f"{{'for': '{x}', 'specifications': NEW}} if k == 0 else None", returns="Change", constants=new),
            "criterion.v1": spec(f"[τ] once, exactly version 2 of the criterion of {x}", ["k"], f"k == 0 and carried == [['{x}', 'criterion', 2]]",
                                 candidate="Change", carried="[[s['abstraction'], s['role'], s['version']] for s in w['specifications']]")}


def acting(other):
    ctx = ["k", f"n_{other}"]
    return {"ontology.v1": spec(f"[ω] act once, after an event of {other}", ctx, f"{{'act': 1}} if k == 0 and n_{other} > 0 else None", returns="Act"),
            "criterion.v1": spec(f"[τ] version 1: once, after an event of {other}", ctx, f"k == 0 and n_{other} > 0 and w['act'] == 1", candidate="Act"),
            "criterion.v2": spec("[τ] version 2: no act", ["k"], "k < 0 and w['act'] == 1", candidate="Act")}


system("change-foreign", "A change of versions carried by an event of another stream", CHANGE, {**count("authority_1"), **count("authority_2")},
       {"authority_1": authority_carrying("a"), "authority_2": authority_carrying("b"), "a": acting("authority_2"), "b": acting("authority_1")},
       {"events": 11, "values": {"a": [], "b": []}}, """
`authority_1` carries version 2 of the criterion of `a`, and `authority_2` that of `b`. Version 1 of `a` admits an act
after an event of `authority_2`, version 1 of `b` after an event of `authority_1`; version 2 of each admits nothing.

Condition (W3) of Theorem W fails, since the versions of `a` change by an event of another stream. A copy on which `a` acts
may hold the change of `b` and not its own, and the copy of `b` the reverse. Then the act of `a` belongs before `authority_1`,
that before the act of `b`, that before `authority_2` and that before the act of `a` (Counterexample 7).
""")


def own(x, mine, other):
    ctx = [f"n_{mine}", f"n_{other}", f"all_{x}"]
    new = {"NEW": {"$specifications": [f"{x}/criterion.v2"]}}
    body = dict(changed=f"any(len(e['specifications']) > 0 for e in all_{x})", acted=f"any(e['act'] == 1 for e in all_{x})")
    return {"ontology.v1": spec(f"[ω] adopt version 2 once {mine} has stated it; otherwise act after an event of {other}", ctx,
                                f"{{'act': 0, 'specifications': NEW}} if n_{mine} > 0 and not changed else ({{'act': 1, 'specifications': []}} if n_{other} > 0 and not changed and not acted else None)",
                                returns="Step", constants=new, **body),
            "criterion.v1": spec(f"[τ] version 1: the change that {mine} has stated, or one act after an event of {other}", ctx,
                                 f"(w['act'] == 0 and n_{mine} > 0 and carried == [['{x}', 'criterion', 2]]) or (w['act'] == 1 and n_{other} > 0 and not acted and carried == [])",
                                 candidate="Step", carried="[[s['abstraction'], s['role'], s['version']] for s in w['specifications']]", **body),
            "criterion.v2": spec("[τ] version 2: nothing", [f"all_{x}"], f"len(all_{x}) < 0 and w['act'] == 1", candidate="Step")}


approval = lambda x: {"ontology.v1": spec(f"[ω] once, the statement that {x} is to change", ["k"], f"{{'for': '{x}'}} if k == 0 else None", returns="Approval"),
                      "criterion.v1": spec("[τ] once", ["k"], f"k == 0 and w['for'] == '{x}'", candidate="Approval")}
system("change-own", "The same change of versions, carried by an event of the own stream",
       {**NOTE, "Step": {"record": {"act": "integer", "specifications": {"list": "specification"}}}},
       {**count("authority_1"), **count("authority_2"), **every("a", "Step"), **every("b", "Step")},
       {"authority_1": approval("a"), "authority_2": approval("b"), "a": own("a", "authority_1", "authority_2"), "b": own("b", "authority_2", "authority_1")},
       {"events": 13}, """
The system of [`change-foreign`](../change-foreign/DESIGN.md) with one difference: an authority only states that a change is
due, and `a` and `b` carry their own next version, in an event of their own stream, once they have read the statement. The place of
the change among the events of `a` is then a fact of its own stream. The previous version governs the
change itself. Every read-respecting order in this example passes the index, version and criterion checks.
""")


# ---- Part B: the merge of examples/passage/snapshot, naming its reads ------------------------------------------

N, K, P, BELOW = 4, 12, 7, 10
M = [f"m{j}" for j in range(1, N + 1)]
LISTS = "[" + ", ".join(f"all_{m}" for m in M) + "]"
member = {"ontology.v1": {"note": "[ω] boundary: one presence report, a draw below 10; present when it is below P",
                          "boundary": True, "returns": "Report", "inputs": {"context": {}}},
          "criterion.v1": spec("[τ] at most K reports, each one draw below 10", ["k"], "k < K and len(w) == 1 and 0 <= w[0] < 10", candidate="Report")}
ctx = [f"all_{m}" for m in M] + ["k", "all_merge"]
present = "[j + 1 for j in range(N) if {s}[j] > 0 and lists[j][{s}[j] - 1][0] < P]"
common = dict(lists=LISTS, before="all_merge[-1]['seen'] if len(all_merge) > 0 else [0, 0, 0, 0]")
system("snapshot-named", "The passage of examples/passage/snapshot with a merge that names its reads",
       {"Report": {"list": "integer"}, "Round": {"record": {"r": "integer", "present": {"list": "integer"}, "seen": {"list": "integer"}}},
        "Passage": {"record": {"round": "integer"}}},
       {**{k: v for m in M for k, v in every(m, "Report").items()}, **every("merge", "Round")},
       {**{m: member for m in M},
        "merge": {"ontology.v1": spec("[ω] who is present by the latest reports, with the number of reports read of each; after a new report", ctx,
                                      "{'r': k + 1, 'present': here, 'seen': seen} if sum(seen) > sum(before) else None", returns="Round",
                                      **common, seen="[len(x) for x in lists]", here=present.format(s="seen")),
                  "criterion.v1": spec("[τ] the reports it names are recorded and give this round; it names more than the round before", ctx,
                                       "named and w['r'] == k + 1 and w['present'] == here", candidate="Round", **common,
                                       named="len(w['seen']) == N and all(before[j] <= w['seen'][j] <= len(lists[j]) for j in range(N)) and sum(w['seen']) > sum(before)",
                                       here=present.format(s="w['seen']").replace("] if", "] if").replace("[j + 1 for j in range(N) if ", "[j + 1 for j in range(N) if named and "))},
        "passage": {"ontology.v1": spec("[ω] pass once, at the first complete round", ["k", "all_merge"], "{'round': full[0]['r']} if k == 0 and len(full) > 0 else None",
                                        returns="Passage", full="[x for x in all_merge if len(x['present']) == N]"),
                    "criterion.v1": spec("[τ] once, at the first complete round", ["k", "all_merge"], "k == 0 and len(full) > 0 and w['round'] == full[0]['r']",
                                         candidate="Passage", full="[x for x in all_merge if len(x['present']) == N]")}},
       {"events": 74}, """
Four members report presence, a merge records who is present by the latest reports, and a passage needs a complete round. In
[`examples/passage/snapshot`](../../../../examples/passage/snapshot/DESIGN.md) the criterion of the merge compares the round with the latest
reports at the moment of the judgment. Here a round also states, in `seen`, how many reports of each member it has read, and the
criterion judges the round on those reports. Judgment replay succeeds even with additional reports. Full
replay can fail because the ontology recomputes the current lengths instead of reading the stored `seen`.
""", constants={"N": N, "K": K, "P": P}, sources={m: {"random": {"seed": 100 + j, "size": 1, "below": BELOW}} for j, m in enumerate(M, 1)})
