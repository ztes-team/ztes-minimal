"""Run the order-evidence study (DESIGN.md, X4) and write its results.

    python experiments/order-evidence/run.py            # compute and write results/
    python experiments/order-evidence/run.py --check    # compute again and compare with results/

A few seconds on one core: 168 + 136 executions of examples/payment and 46 of
examples/passage/snapshot, each verified by R2, and exhaustive searches over sets of confirmations.
"""
import argparse
import hashlib
import itertools
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from ztes.substrate import lookups  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.substrate.z0 import ADMITTED  # noqa: E402
from ztes.system.system import System  # noqa: E402

RESULTS = HERE / "results"
PAYMENT = ROOT / "examples" / "payment"
SNAPSHOT = ROOT / "examples" / "passage" / "snapshot"
PLAN = [{"phase": 1}, {"phase": 2}, {"phase": 3}]          # no KPI step: the record is what is judged
quiet = lambda *_: None
canon = lambda x: json.dumps(x, sort_keys=True, ensure_ascii=False)


# ---- executing one order ----------------------------------------------------------------------

def execute(system_dir, invocations, decision):
    """Execute the abstractions `invocations` in this order, one invocation each, on a new record.

    `decision` is the abstraction of D; its invocation is the one at the index of the single None
    in `invocations`, which is replaced by it. Returns the record, the step of D (prefix length,
    result, candidate, activation) and the result of every step.
    """
    s, st = System(str(system_dir)), MemoryStore()
    steps, at_d = [], {}

    def phase3(system, z0, _limit, _log):
        for a in invocations:
            name = decision if a is None else a
            source = system.sources.get(name)
            result, w = z0.execute(name, source.next() if source else None)
            n = z0.position
            steps.append((name, result))
            if a is None:
                P = read(z0.store, n)
                at_d.update(n=n, result=result, candidate=w,
                            activation=[lookups.active(P, name, "criterion"), lookups.active(P, name, "ontology")])

    s.run(st, log=quiet, plan=PLAN, phase3=phase3)
    return [dict(e) for e in read(st)], at_d, steps


def occurrences(C):
    """Each execution event of the record named by its stream and index: {position: (stream, index)}."""
    count, out = {}, {}
    for n, e in enumerate(C):
        c = e["coord"]
        if c["kind"] == "exec":
            count[c["abstraction"]] = count.get(c["abstraction"], 0) + 1
            out[n] = (c["abstraction"], count[c["abstraction"]])
    return out


def streams(C):
    out = {}
    for e in C:
        if e["coord"]["kind"] == "exec":
            out.setdefault(e["coord"]["abstraction"], []).append(e["payload"])
    return out


# ---- order evidence: sufficient sets and costs ------------------------------------------------

def sufficient(S, fam, h0, goal):
    """S is sufficient for `goal` at h0: every history of fam that agrees with h0 on S has the same goal."""
    side = {x: x in h0["J"] for x in S}
    return all(h[goal] == h0[goal] for h in fam if all((x in h["J"]) == side[x] for x in S))


def smallest(Z, fam, h0, goal):
    """All smallest sufficient sets (sorted tuples), by increasing size; [] if none."""
    for k in range(len(Z) + 1):
        found = [S for S in itertools.combinations(Z, k) if sufficient(S, fam, h0, goal)]
        if found:
            return found
    return []


def completion(S, Z, fam, h0):
    """r(S): the least number of further confirmations that make S sufficient for B."""
    rest = [x for x in Z if x not in S]
    for k in range(len(rest) + 1):
        if any(sufficient(tuple(S) + U, fam, h0, "B") for U in itertools.combinations(rest, k)):
            return k
    raise ValueError("B has no sufficient set")


def costs(Z, fam, h0):
    """a, b, d, the smallest sets for Q and B, r and K of each smallest set for Q, K_min, K_max."""
    fam = list({canon([sorted(h["J"]), h["Q"], h["B"]]): h for h in fam}.values())  # equal answers
    Gamma, Theta = smallest(Z, fam, h0, "Q"), smallest(Z, fam, h0, "B")
    fam_Q = [h for h in fam if h["Q"] == h0["Q"]]
    a, b = len(Gamma[0]), len(Theta[0])
    d = len(smallest(Z, fam_Q, h0, "B")[0])
    r = {canon(list(S)): completion(S, Z, fam, h0) for S in Gamma}
    K = [a + v for v in r.values()]
    return {"a": a, "b": b, "d": d, "Q_proofs": [list(S) for S in Gamma], "B_proofs": [list(S) for S in Theta],
            "r": r, "K_min": min(K), "K_max": max(K)}


def history(J, activation, outcome, R):
    J = frozenset(J)
    return {"J": J, "Q": canon([activation, outcome]), "B": canon([activation, sorted(J & R)])}


# ---- Part P and Part S: examples/payment -----------------------------------------------------

TOKENS = ("R1", "R2", "R3", "F1", "F2", "F3", "T", "O", "D")
ABSTRACTION = {"R": "requests", "F": "fraud_check", "T": "transfer", "O": "override"}
NAME = {("requests", i): f"R{i}" for i in (1, 2, 3)} | {("fraud_check", i): f"F{i}" for i in (1, 2, 3)} | {
    ("transfer", 1): "T", ("override", 1): "O"}
COVER = [("R1", "R2"), ("R2", "R3"), ("F1", "F2"), ("F2", "F3"), ("R1", "F1"), ("R2", "F2"), ("R3", "F3"),
         ("F1", "T"), ("T", "D"), ("F2", "O"), ("F2", "D")]
V = ("R1", "R2", "R3", "F1", "F2", "F3", "T", "O")         # Z = R = V for B (all streams `transfer` reads)


def closure(pairs, elements):
    before = {x: set() for x in elements}
    for x, y in pairs:
        before[y].add(x)
    changed = True
    while changed:
        changed = False
        for y in elements:
            new = set().union(*(before[x] for x in before[y])) - before[y]
            if new:
                before[y] |= new
                changed = True
    return before


def extensions_stepwise(before, elements, allow=lambda prefix, x: True):
    """Linear extensions by choosing, step by step, an element whose predecessors are all placed."""
    out = []

    def grow(prefix, left):
        if not left:
            out.append(tuple(prefix))
            return
        for x in sorted(left):
            if before[x] <= set(prefix) and allow(prefix, x):
                grow(prefix + [x], left - {x})

    grow([], set(elements))
    return out


def extensions_filtered(before, elements):
    """Linear extensions by filtering all permutations."""
    out = []
    for p in itertools.permutations(sorted(elements)):
        pos = {x: i for i, x in enumerate(p)}
        if all(pos[x] < pos[y] for y in elements for x in before[y]):
            out.append(p)
    return out


def scheduler_rule(prefix, x):
    """§4.9.3: D is invoked only if, when R3 is recorded and F3 is not, O is recorded."""
    return x != "D" or not ("R3" in prefix and "F3" not in prefix) or "O" in prefix


def payment_run(order):
    invocations = [None if t == "D" else ABSTRACTION[t[0]] for t in order]
    C, at_d, steps = execute(PAYMENT, invocations, "transfer")
    occ = occurrences(C)
    J = {NAME[v] for n, v in occ.items() if n < at_d["n"] and v in NAME}
    others = [r for (name, r), t in zip(steps, order) if t != "D"]
    s = streams(C)
    return {
        "order": " ".join(order),
        "J_from_record": sorted(J),
        "J_from_order": sorted(order[:order.index("D")]),
        "surrounding_admitted": all(r == ADMITTED for r in others),
        "streams": canon({k: s.get(k, []) for k in ("requests", "fraud_check", "override")}
                         | {"transfer_1": s.get("transfer", [])[:1]}),
        "candidate": canon(at_d["candidate"]),
        "activation": at_d["activation"],
        "admitted": at_d["result"] == ADMITTED,
        "events": len(C),
        "R2": verify(C) == [],
    }


def position(J):
    """L: D < R3, M: R3 < D < F3, H: F3 < D; + when O < D."""
    p = "H" if "F3" in J else "M" if "R3" in J else "L"
    return p + ("+" if "O" in J else "-")


def part_p(log):
    before = closure(COVER, TOKENS)
    step, filt = extensions_stepwise(before, TOKENS), extensions_filtered(before, TOKENS)
    log(f"Part P: {len(step)} linear extensions (stepwise), {len(filt)} (filtered)")
    rows = [payment_run(o) for o in step]
    log(f"   executed {len(rows)} orders")
    R = frozenset(V)
    fam = [history(r["J_from_record"], r["activation"], r["admitted"], R) for r in rows]
    by = {}
    for r, h in zip(rows, fam):
        by.setdefault(position(h["J"]), []).append((r, h))
    table = {}
    for cls in ("L+", "L-", "M+", "M-", "H+", "H-"):
        r0, h0 = by[cls][0]
        c = costs(V, fam, h0)
        size = [h for h in fam if (h["Q"] == h0["Q"])]                       # the size of the record reveals Q
        both = [h for h in size if len(h["J"]) == len(h0["J"])]
        table[cls] = {"executions": len(by[cls]), "J": sorted(h0["J"]), "admitted": r0["admitted"],
                      "events": r0["events"], **c,
                      "b_size_revealed": costs(V, size, h0)["b"], "a_size_revealed": costs(V, size, h0)["a"],
                      "b_size_and_count_revealed": costs(V, both, h0)["b"]}
    return before, step, filt, rows, fam, table


def common_relations(orders):
    first = orders[0]
    pairs = [(x, y) for i, x in enumerate(first) for y in first[i + 1:]]
    return sorted((x, y) for x, y in pairs if all(o.index(x) < o.index(y) for o in orders))


def part_s(before, step, rows_p, log):
    filtered = [o for o in step if scheduler_rule(list(o[:o.index("D")]), "D")]
    generated = extensions_stepwise(before, TOKENS, allow=scheduler_rule)
    log(f"Part S: {len(filtered)} orders by filtering Part P, {len(generated)} generated with the rule")
    rows = [payment_run(o) for o in generated]
    base = {r["order"]: r for r in rows_p}
    same = all({k: r[k] for k in ("J_from_record", "streams", "candidate", "admitted", "activation")}
               == {k: base[r["order"]][k] for k in ("J_from_record", "streams", "candidate", "admitted", "activation")}
               for r in rows)
    R = frozenset(V)
    fam = [history(r["J_from_record"], r["activation"], r["admitted"], R) for r in rows]
    per = {}
    for h in fam:
        cls = position(h["J"])
        if cls not in per:
            per[cls] = {"executions": 0, **costs(V, fam, h)}
        per[cls]["executions"] += 1
    rel_p, rel_s = common_relations(step), common_relations(generated)
    lp = len(extensions_stepwise(closure(rel_s, TOKENS), TOKENS))
    excluded = [o for o in step if o not in set(generated)]
    restored = []
    for o in excluded:                                                       # F3: restore one order
        fam_o = fam + [history(base[" ".join(o)]["J_from_record"], base[" ".join(o)]["activation"],
                               base[" ".join(o)]["admitted"], R)]
        h0 = next(h for h in fam if position(h["J"]) == "M+")
        c = costs(V, fam_o, h0)
        restored.append({"order": " ".join(o), "b": c["b"], "K_min": c["K_min"], "K_max": c["K_max"]})
    return {
        "orders_filtered": len(filtered), "orders_generated": len(generated),
        "generated_equals_filtered": sorted(generated) == sorted(filtered),
        "excluded": len(excluded), "excluded_all_M-": all(position(set(o[:o.index("D")])) == "M-" for o in excluded),
        "admitted": sum(r["admitted"] for r in rows), "refused": sum(not r["admitted"] for r in rows),
        "R2_all": all(r["R2"] for r in rows), "surrounding_admitted_all": all(r["surrounding_admitted"] for r in rows),
        "same_as_part_P": same, "intersections": per,
        "common_relations_P": len(rel_p), "common_relations_S": len(rel_s), "same_common_relations": rel_p == rel_s,
        "extensions_of_common_relations": lp, "restored": restored,
    }, rows


def part_f(fam_p):
    reps = {}
    for h in fam_p:
        reps.setdefault(position(h["J"]), h)
    classes = ("L+", "L-", "M+", "M-", "H+", "H-")
    rows = []
    for k in range(1, 7):
        for sub in itertools.combinations(classes, k):
            fam = [reps[c] for c in sub]
            for actual in sub:
                c = costs(V, fam, reps[actual])
                rows.append({"subfamily": list(sub), "actual": actual, "a": c["a"], "b": c["b"], "d": c["d"],
                             "K_min": c["K_min"], "K_max": c["K_max"]})
    by_size = {}
    for r in rows:
        t = by_size.setdefault(len(r["subfamily"]), {"subfamilies": set(), "pairs": 0, "no_excess": 0,
                                                     "excess_by_choice": 0, "excess_always": 0})
        t["subfamilies"].add(tuple(r["subfamily"]))
        t["pairs"] += 1
        t["no_excess" if r["K_max"] == r["b"] else "excess_always" if r["K_min"] > r["b"] else "excess_by_choice"] += 1
    table = {str(k): {**v, "subfamilies": len(v["subfamilies"])} for k, v in sorted(by_size.items())}
    return rows, table


# ---- Part N: examples/passage/snapshot -------------------------------------------------------

def reference_order():
    s, st = System(str(SNAPSHOT)), MemoryStore()
    s.run(st, log=quiet, plan=PLAN)
    C = [dict(e) for e in read(st)]
    return [e["coord"]["abstraction"] for e in C if e["coord"]["kind"] == "exec"
            and e["coord"]["abstraction"] != "passage"], C


def part_n(log):
    order, C_agenda = reference_order()
    merges = [i for i, a in enumerate(order) if a == "merge"]
    m3, m12 = merges[2], merges[11]
    after_merge = merges[2:]                                                 # D after M3 ... M12
    after_member = [i for i in range(m3 + 1, m12) if order[i] != "merge"]   # control: between M3 and M12
    log(f"Part N: {len(order)} surrounding invocations, {len(merges)} rounds; "
        f"{len(after_merge)} + {len(after_member)} positions of D")
    ref = streams(C_agenda)
    rows = []
    for i in sorted(after_merge + after_member):
        inv = order[:i + 1] + [None] + order[i + 1:]
        C, at_d, steps = execute(SNAPSHOT, inv, "passage")
        occ = occurrences(C)
        s = streams(C)
        J = {f"M{k}" for n, (a, k) in occ.items() if n < at_d["n"] and a == "merge"}
        rows.append({
            "after": f"{order[i]}#{sum(1 for a in order[:i + 1] if a == order[i])}",
            "control": i in after_member,
            "merge_prefix": len(J), "J": sorted(J, key=lambda x: int(x[1:])),
            "streams_same": all(s.get(a) == ref.get(a) for a in ("m1", "m2", "m3", "m4", "merge")),
            "surrounding_admitted": all(r == ADMITTED for (a, r), t in zip(steps, inv) if t is not None),
            "candidate": canon(at_d["candidate"]), "activation": at_d["activation"],
            "admitted": at_d["result"] == ADMITTED, "R2": verify(C) == [],
        })
    first_complete = next(r["r"] for r in ref["merge"] if len(r["present"]) == 4)
    Z = tuple(f"M{k}" for k in range(1, 13))
    R = frozenset(Z)
    out = {"rounds": len(ref["merge"]), "first_complete_round": first_complete,
           "candidates": sorted({r["candidate"] for r in rows}), "families": {}}
    for label, fam_rows in (("10", [r for r in rows if not r["control"]]), ("46", rows)):
        fam = [history(r["J"], r["activation"], r["admitted"], R) for r in fam_rows]
        per = {}
        for h in fam:
            k = str(len(h["J"]))
            if k not in per:
                c = costs(Z, fam, h)
                per[k] = {"executions": 0, "a": c["a"], "b": c["b"], "d": c["d"],
                          "r_empty": c["r"].get(canon([])), "K_min": c["K_min"], "K_max": c["K_max"],
                          "B_proofs": c["B_proofs"]}
            per[k]["executions"] += 1
        out["families"][label] = {"executions": len(fam_rows), "distinct_prefixes": len(per), "per_prefix": per}
    return out, rows


# ---- summary ---------------------------------------------------------------------------------

def summarize(p, s, f, n):
    before, step, filt, rows, fam, table = p
    P15 = {"L+": (7, ("O", "R3")), "L-": (15, ("O", "R3")), "M+": (30, ("F3", "O", "R3")),
           "M-": (32, ("F3", "O", "R3")), "H+": (63, ("F3", "O")), "H-": (21, ("F3", "O"))}
    m_plus = s["intersections"]["M+"]
    others = [v for k, v in s["intersections"].items() if k != "M+"]
    f_rows, f_table = f
    expected_f = {"1": (6, 0, 0), "2": (30, 0, 0), "3": (40, 20, 0), "4": (40, 20, 0), "5": (24, 4, 2), "6": (6, 0, 0)}
    unavoidable = [r for r in f_rows if r["K_min"] > r["b"]]
    ends = {"L+", "L-", "H+", "H-"}
    n10, n46 = n["families"]["10"], n["families"]["46"]
    want_b = {str(k): (1 if k in (3, 12) else 2) for k in range(3, 13)}
    nrows = n["rows"]
    return {
        "P1": len(step) == 168 and sorted(step) == sorted(filt),
        "P2": all(r["surrounding_admitted"] and r["R2"] and r["J_from_record"] == r["J_from_order"] for r in rows)
        and len({r["streams"] for r in rows}) == 1 and len({r["candidate"] for r in rows}) == 1
        and all(r["events"] == (18 if r["admitted"] else 17) for r in rows),
        "P3": all(r["admitted"] == ("O" in r["J_from_record"]) for r in rows)
        and sum(r["admitted"] for r in rows) == 100 and sum(not r["admitted"] for r in rows) == 68,
        "P4": all(table[c]["executions"] == P15[c][0] for c in P15),
        "P5": all(table[c]["a"] == 1 and table[c]["Q_proofs"] == [["O"]]
                  and [sorted(x) for x in table[c]["B_proofs"]] == [list(P15[c][1])]
                  and table[c]["d"] == table[c]["b"] - 1 == table[c]["r"][canon(["O"])]
                  and table[c]["K_min"] == table[c]["K_max"] == table[c]["b"] for c in P15)
        and [table[c]["b"] for c in ("L+", "M+", "H+")] == [2, 3, 2],
        "P6": all(table[c]["a_size_revealed"] == 0 for c in P15)
        and [table[c]["b_size_revealed"] for c in ("L+", "M+", "H+", "L-", "M-", "H-")] == [1, 2, 1, 1, 2, 1]
        and all(table[c]["b_size_and_count_revealed"] == 0 for c in P15),
        "S1": s["orders_generated"] == s["orders_filtered"] == 136 and s["generated_equals_filtered"]
        and s["excluded"] == 32 and s["excluded_all_M-"] and s["admitted"] == 100 and s["refused"] == 36
        and len(s["intersections"]) == 5 and s["same_as_part_P"] and s["R2_all"] and s["surrounding_admitted_all"],
        "S2": s["common_relations_P"] == s["common_relations_S"] == 23 and s["same_common_relations"]
        and s["extensions_of_common_relations"] == 168,
        "S3": m_plus["executions"] == 30 and (m_plus["a"], m_plus["b"], m_plus["d"]) == (1, 2, 2)
        and m_plus["Q_proofs"] == [["O"]] and [sorted(x) for x in m_plus["B_proofs"]] == [["F3", "R3"]]
        and m_plus["r"][canon(["O"])] == 2 and m_plus["K_min"] == m_plus["K_max"] == 3
        and sum(v["executions"] for v in others) == 106 and all(v["K_min"] == v["K_max"] == v["b"] for v in others),
        "F1": len(unavoidable) == 2
        and all(ends <= set(r["subfamily"]) and len(r["subfamily"]) == 5 and r["actual"] in ("M+", "M-")
                and (r["a"], r["b"], r["d"], r["K_min"], r["K_max"]) == (1, 2, 2, 3, 3) for r in unavoidable),
        "F2": len(f_rows) == 192 and sum(r["K_max"] > r["b"] for r in f_rows) == 46
        and all((f_table[k]["no_excess"], f_table[k]["excess_by_choice"], f_table[k]["excess_always"]) == v
                for k, v in expected_f.items()),
        "F3": len(s["restored"]) == 32 and all((x["b"], x["K_min"], x["K_max"]) == (3, 3, 3) for x in s["restored"]),
        "N1": len(nrows) == 46 and all(r["streams_same"] and r["surrounding_admitted"] and r["admitted"] and r["R2"]
                                       for r in nrows)
        and len(n["candidates"]) == 1 and len({canon(r["activation"]) for r in nrows}) == 1,
        "N2": n["rounds"] == 12 and n["first_complete_round"] == 3 and json.loads(n["candidates"][0])["round"] == 3,
        "N3": all(v["a"] == 0 for fam in (n10, n46) for v in fam["per_prefix"].values()),
        "N4": n10["executions"] == 10 and n46["executions"] == 46
        and n10["distinct_prefixes"] == n46["distinct_prefixes"] == 10
        and all({k: (v["b"], v["d"], v["r_empty"], v["K_min"]) for k, v in fam["per_prefix"].items()}
                == {k: (b, b, b, b) for k, b in want_b.items()} for fam in (n10, n46)),
    }


def compute(log=print):
    p = part_p(log)
    s, s_rows = part_s(p[0], p[1], p[3], log)
    f = part_f(p[4])
    n, n_rows = part_n(log)
    n["rows"] = n_rows
    summary = summarize(p, s, f, n)
    log("   " + "  ".join(f"{k} {'true' if v else 'FALSE'}" for k, v in summary.items()))
    return {
        "payment.json": {"orders": p[3], "intersections": p[5]},
        "scheduling-rule.json": {**s, "orders": s_rows},
        "subfamilies.json": {"pairs": f[0], "by_size": f[1]},
        "snapshot.json": n,
        "summary.json": summary,
    }


def dump(x):
    return json.dumps(x, indent=1, ensure_ascii=False, sort_keys=True) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    out = compute(log=print)
    if a.check:
        bad = [f for f, x in out.items() if (RESULTS / f).read_text(encoding="utf-8") != dump(x)]
        print("results agree" if not bad else f"results differ: {bad}")
        sys.exit(1 if bad else 0)
    RESULTS.mkdir(exist_ok=True)
    sums = []
    for f, x in out.items():
        text = dump(x)
        (RESULTS / f).write_text(text, encoding="utf-8")
        sums.append(f"{hashlib.sha256(text.encode()).hexdigest()}  {f}")
    (RESULTS / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    print(json.dumps(out["summary.json"], indent=1))


if __name__ == "__main__":
    main()
