"""Reproducible evidence for contextual reuse, restricted to the supplied business fixtures.

Run from the repository root with python experiments/contextual-reuse/run.py.
No writes unless --out is supplied. No modification of the runtime or source systems.
"""
import argparse
import importlib.util
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MODEL = ROOT / "examples" / "computability" / "structural-memoization"
THREAD = MODEL / "thread"
sys.path.insert(0, str(ROOT))
sys.path.insert(1, str(MODEL))

from ztes.model import epistemic, judge, language, realize
from ztes.model.view import Record, Index
from ztes.substrate.lookups import active, load
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read
from ztes.system.authoring import read_directory
from ztes.system.system import System


def check(ok, detail):
    if not ok:
        raise AssertionError(detail)


def module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def events(C, name):
    return [e for e in C if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == name]


def one(C, name, case):
    hits = [e for e in events(C, name) if e["payload"].get("case") == case]
    check(len(hits) == 1, (name, case))
    return hits[0]


def before(C, e):
    return C[:e["coord"]["n"]]


def execute(name, hide=False):
    definition = read_directory(THREAD / name)
    if hide:
        # A counterfactual policy, declared BEFORE registration. No edited history.
        for policy in definition["constants"]["POLICIES"]:
            policy["precedents"] = []
        definition.pop("expect", None)
    store = MemoryStore()
    System.from_dict(definition).run(store, log=lambda *a: None)
    C = list(read(store))
    check(not verify(C), ("replay", name, hide))
    return C


def cached_filter():
    # Repeat and rewind a prefix on the same index, including distinct events with equal content.
    values = [2, 1, 2, 4, 3, 6]
    data = [{"coord": {"kind": "exec", "abstraction": "report"}, "payload": {"v": v}} for v in values]
    ix = Index()
    for i, e in enumerate(data):
        ix.add(i, e)
    C = Record(data, len(data), ix)
    lengths = (0, 2, 4, 6, 3, 6, 1, 5)
    spec = {"from": "report", "select": "all", "type": {"record": {"v": "integer"}},
            "where": "x['v'] % 2 == 0"}

    def series():
        return [epistemic.bind(C[:n], "r", spec, {}, language.SAFE) for n in lengths]

    with patch.object(epistemic, "expression", wraps=epistemic.expression) as watcher:
        cached = series()
        n_cached = watcher.call_count
        watcher.reset_mock()
        with patch.object(epistemic, "_reads_only_x", return_value=False):
            direct = series()
        n_direct = watcher.call_count
    ref = [[{"v": v} for v in values[:n] if v % 2 == 0] for n in lengths]
    check(cached == direct == ref, "filter over prefixes")
    check((n_cached, n_direct) == (6, sum(lengths)), "filter counts")
    dep = dict(spec, where="x['v'] > LIMIT")
    check(not epistemic._reads_only_x(dep["where"], {"LIMIT": 0}, language.SAFE), "free input")
    out = [epistemic.bind(C, "r", dep, {"LIMIT": k}, language.SAFE) for k in (1, 4, 1)]
    check(out[0] == out[2] != out[1] and len(ref[3]) == 4, "mutable dependency")
    return dict(prefixes=lengths, direct=n_direct, cached=n_cached,
                equal_content_distinct_occurrences=ref[3][:2], limit_output_lengths=list(map(len, out)))


def disputes():
    ex = module(MODEL / "experiment.py", "supply_disputes")
    reports, records, rows = {}, {}, {}
    for mode in ("cold", "warm", "unpublished", "exclusion", "stricter", "version_change"):
        r, C, _ = ex.run_case(mode)
        check(not verify(C), mode)
        reports[mode], records[mode] = r, C
        p = r["target_plan"]
        rows[mode] = dict(origin=p["origin"], visible=r["snapshot"]["visible"],
                          tests=p["metrics"]["tested"], credit=r["target_candidate"]["credit"],
                          status=r["settlement_status"], local=r["local_checks"])
    comparison = ex.check_comparison(reports, records)
    check(reports["warm"]["target_candidate"] == reports["exclusion"]["target_candidate"],
          "same proposed content in the two cases")
    check(rows["exclusion"]["local"]["attempt_appended_nothing"], "excluded payment")
    return dict(runs=rows, distinct_ancestors=comparison["reductions"])


def calls(action, *args):
    # Independent recount at a recorded prefix, not wall time or the total cost of running Z0.
    count = 0

    def observer(frame, kind, arg):
        nonlocal count
        if kind == "call" and frame.f_code.co_name == "proof_error" and frame.f_code.co_filename == "<library>":
            count += 1

    previous = sys.getprofile()
    sys.setprofile(observer)
    try:
        value = action(*args)
    finally:
        sys.setprofile(previous)
    return value, count


def revisit(C, e):
    p = before(C, e)
    y, no = calls(realize, p, load(p, active(p, "plan", "ontology")))
    accepted, nt = calls(judge, p, load(p, active(p, "plan", "criterion")), y)
    check(y == e["payload"] and accepted, "original candidate and judgment")
    t = len(y["trace"])
    check((no, nt) == ((t, t + 1) if t else (1, 1)), (y["case"], t, no, nt))
    return dict(case=y["case"], origin=y["origin"], tested=t, ontology=no, criterion=nt)


def costs():
    traces, original, report = {}, None, {}
    for key, name, hide in (("baseline", "scaling", True), ("prune", "scaling-pruned", True),
                            ("reuse", "scaling", False), ("both", "scaling-pruned", False)):
        C = execute(name, hide)
        plans = events(C, "plan")
        rows = [revisit(C, e) for e in plans]
        check(len(rows) == 8 and len(events(C, "settle")) == 8, key)
        check(sum(row["origin"] == "reuse" for row in rows) == (0 if hide else 4), key)
        projection = {e["payload"]["case"]: {k: v for k, v in e["payload"].items()
                       if k not in ("origin", "publication")} for e in events(C, "settle")}
        check(len(projection) == 8, "unique settlements")
        if original is None:
            original = projection
        check(projection == original, "different economic projection")
        traces[key] = {e["payload"]["case"]: e["payload"]["trace"] for e in plans}
        report[key] = dict(cases=rows, recorded_events=len(C),
                           **{f: sum(r[f] for r in rows) for f in ("tested", "ontology", "criterion")})

    def tests(key):
        return {(case, tuple(t["order"])) for case, trace in traces[key].items() for t in trace}

    base, pruned, memo, mix = (tests(k) for k in ("baseline", "prune", "reuse", "both"))
    check(pruned <= base and memo <= base and mix == pruned & memo, "same obligations")
    for key in traces:
        check(len(tests(key)) == report[key]["tested"], "distinct order per case")
    removed, hits = base - pruned, base - memo
    reasons = Counter()
    for case, trace in traces["baseline"].items():
        left = {tuple(t["order"]): t["reason"] for t in traces["prune"][case]}
        check(trace[-1] == traces["prune"][case][-1] and trace[-1]["reason"] == "verified", case)
        for t in trace:
            order = tuple(t["order"])
            if order in left:
                check(left[order] == t["reason"], case)
                continue
            # Every omission must have a retained, strictly shorter priority violation.
            why = [left[order[:i]] for i in range(1, len(order)) if left.get(order[:i]) == "priority"]
            check(why and t["reason"] == "priority", (case, order, t))
            reasons[why[0]] += 1
    check((len(base), len(pruned), len(memo), len(mix)) == (816, 68, 408, 34), "four cells")
    check(sum(reasons.values()) == len(removed), "unmatched omission")
    return dict(cells=report, omitted=dict(pruning=len(removed), memoization=len(hits),
                intersection=len(removed & hits), memoization_only=len(hits - removed),
                both_savings=len(removed | hits), reasons=dict(reasons)), settlement_projection=original)

def accepts(C, e, value):
    p = before(C, e)
    return judge(p, load(p, active(p, e["coord"]["abstraction"], "criterion")), value)


def negative_controls():
    R, G = execute("regions"), execute("governed")
    # A matching structure that exists outside the target cut.
    D = one(R, "plan", "D")
    p1 = events(R, "catalogue")[0]["payload"]
    check(one(R, "snapshot", "D")["payload"]["visible"] == [] and
          D["payload"]["signature"] == p1["signature"] and D["payload"]["origin"] == "fresh",
          "scope of publication")
    alleged = dict(D["payload"], origin="reuse", trace=[], publication=1,
                   metrics=dict(expansions=0, inspected=1, tested=0, proofs=1))
    check(not accepts(R, D, alleged), "out-of-cut reuse")
    # A witness about the old rule cannot veto the decision under a new rule.
    cert, board, mandate, plan, pay = [one(G, k, "X") for k in ("certificate", "board", "mandate", "plan", "settle")]
    chain = [e["coord"]["n"] for e in (cert, board, mandate, plan, pay)]
    check(all(x < y for x, y in zip(chain, chain[1:])), chain)
    check(accepts(G, cert, cert["payload"]) and not accepts(G, cert, dict(cert["payload"], bound=99)),
          "verify the exact bound")
    check(not accepts(G, board, dict(board["payload"], issuer="carrier/X")), "wrong authority")
    funds = one(G, "funding", "X")["payload"]
    check(cert["payload"]["loss"] == funds["owed"] == 110 and
          cert["payload"]["bound"] == sum(funds["limits"][:2]) == 100, "old cap")
    before_change = before(G, mandate)
    old = load(before_change, active(before_change, "settle", "criterion"))
    # Hold the inputs at the later prefix fixed to isolate the change of criterion.
    p = before(G, pay)
    check(not judge(p, old, pay["payload"]) and accepts(G, pay, pay["payload"]) and
          pay["payload"]["draws"] == [60, 40, 10], "version-sensitive settlement")
    f, g = one(G, "plan", "F"), one(G, "plan", "G")
    pubs = [e["payload"] for e in events(G, "catalogue")]
    check(pubs[3]["revalidates"] == 1 and pubs[3]["graph"] == pubs[0]["graph"], "new proof")
    check(f["payload"]["origin"] == "revalidated" and g["payload"]["publication"] == 4,
          "revalidation before reuse")
    stale = dict(g["payload"], publication=1, metrics=dict(g["payload"]["metrics"], inspected=1))
    check(not accepts(G, g, stale), "unrevalidated citation")
    return dict(invisible_reuse_refused=True, wrong_issuer_refused=True, inaccurate_bound_refused=True,
                old_bound=100, loss=110, post_change=pay["payload"]["draws"], chain=chain,
                old_criterion_on_later_input=False, new_criterion_on_later_input=True,
                F=revisit(G, f), G=revisit(G, g), stale_citation_refused=True)


def inspectors():
    path = ROOT / "experiments" / "inspection-evolution" / "run.py"
    if not path.exists():
        raise SystemExit("Missing inspection-evolution in the v8_6 companion tree")
    ex = module(path, "local_inspectors")
    S = ex.inspection()
    coord = [(i, j) for i in range(4) for j in range(4)]
    cuts, attempts, statuses, words = {}, [], Counter(), {}
    for x in coord:
        for word in ex.report_words(*x):
            profile = []
            for v in range(1, 4):
                pair, status, _ = ex.first_attempt(S, word, v)
                profile.append(pair)
                statuses[v, status] += 1
            words[word] = tuple(profile)
            attempts.append((x, tuple(profile)))
            check(cuts.setdefault(x, tuple(profile)) == tuple(profile), ("local order", word))
    check(len(attempts) == 69, "report words")
    # Offline key audit. Keys are already observed values, not a cheaper way of obtaining them.
    partitions = []
    for n in (1, 2, 3):
        classes = {}
        for x, y in cuts.items():
            classes.setdefault(y[:n], []).append(x)
        partitions.append(len(classes))
    check(partitions == [5, 7, 8], "joint profiles")
    last_two = len({p[1:] for p in words.values()})
    check(last_two == 8, "rules 2 and 3 together")
    check(words["LR"] == words["LLLR"], "equal joint key")
    grades = [words[w + "R"][0][0] for w in ("LR", "LLLR")]
    check(grades == [2, 1], "joint key insufficient for update")
    check(sum(statuses[v, "admitted"] for v in (1, 2, 3)) == 116, "release events")
    check(cuts[1, 2][:1] == cuts[2, 2][:1] and cuts[1, 2][:2] != cuts[2, 2][:2],
          "coarser key counterexample")
    # Independently screen the 3^6 partial comparison assignments against actual release outcomes.
    signs = {x: tuple(n >= k for n in x for k in (1, 2, 3)) for x in coord}
    allowed = {}
    for m in product((-1, 0, 1), repeat=6):
        area = [x for x in coord if all(s == -1 or s == b for s, b in zip(m, signs[x]))]
        if area:
            allowed[m] = area
    def eligible(n, x):
        return {m for m, area in allowed.items() if x in area and all(cuts[z][:n] == cuts[x][:n] for z in area)}

    def price(m):
        return 6 - m.count(-1)

    census = {"all": [], "part": [], "none": []}
    for x in coord:
        old, new = eligible(1, x), eligible(3, x)
        a, b = min(map(price, old)), min(map(price, new))
        opt = {m for m in old if price(m) == a}
        survivors = opt & new
        check(new <= old and a <= b and (a == b) == bool(survivors), ("refinement", x))
        census["all" if survivors == opt else "part" if survivors else "none"].append(x)
    check(census["none"] == [(2, 2)] and census["part"] == [(1, 2), (2, 3)], "transfer")
    return dict(report_words=len(attempts), trials=sum(statuses.values()), joint_classes=partitions,
                rules_2_3_classes=last_two, after_appending_R_to_LR_and_LLLR=grades,
                statuses={str(i): {s: statuses[i, s] for s in ("admitted", "false", "Not Yet")}
                          for i in (1, 2, 3)}, old_optima_under_all_rules=census,
                historical=ex.historical_control(S), analogy=ex.analogy(S))


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("--inspection", action="store_true")
    cli.add_argument("--out", type=Path)
    args = cli.parse_args()
    result = dict(event_filter=cached_filter(), cases=disputes(), plans=costs(), controls=negative_controls())
    if args.inspection:
        result["inspection"] = inspectors()
    raw = json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.write_text(raw, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(raw)


if __name__ == "__main__":
    main()
