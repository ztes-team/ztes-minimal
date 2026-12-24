"""Run the study of the authority over a criterion (DESIGN.md, X18) and write its results.

    python experiments/authority/run.py              # compute and write results/
    python experiments/authority/run.py --check      # compute again and compare with results/
    python experiments/authority/run.py --write DIR  # write one system of each variant under DIR

Every script of the family is executed as a system of ZTES Minimal under the agenda and replayed; an
oracle in plain Python gives the decision on every item independently; the two are compared item by
item. A few minutes on one core.
"""
import argparse
import copy
import hashlib
import json
import random
import sys
import time
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))

from ztes.substrate.replay import verify  # noqa: E402
from ztes.substrate.store import MemoryStore, read  # noqa: E402
from ztes.system import workers  # noqa: E402
from ztes.system.authoring import write_directory  # noqa: E402
from ztes.system.system import System  # noqa: E402

RESULTS = HERE / "results"
SYMBOLS = "abcfmpv"
VARIANTS = ("A", "not-a1", "not-a2", "not-a3", "not-a4", "not-a5")
LONGEST = {"A": 4, "not-a1": 3, "not-a2": 3, "not-a3": 3, "not-a4": 3, "not-a5": 3}
WORKER_LONGEST = 2
DECIDERS = ["act", "govern", "meta", "refuse"]

# The alphabet of §3 of the design: the content of each item and who writes it.
CONTENT = {"a": {"kind": "act", "action": "a"}, "b": {"kind": "act", "action": "b"},
           "c": {"kind": "change"}, "f": {"kind": "approve", "by": "authority"}, "m": {"kind": "meta"},
           "p": {"kind": "policy", "allow": "b"}, "v": {"kind": "approve", "by": "authority"}}
WRITER = {"a": "A", "b": "A", "c": "A", "f": "A", "m": "A", "p": "S", "v": "V"}

NOT_ALLOWED = "not allowed by the criterion in force"
NOT_AUTHORISED = "not authorised by the rule in force"
IN_FORCE = "already in force"


def words(longest):
    return ["".join(w) for n in range(1, longest + 1) for w in product(SYMBOLS, repeat=n)]


def inputs(variant):
    """The input lineages of a variant: under not-a1 the agent and the authority share one lineage."""
    return ["commands", "source", "root"] if variant == "not-a1" else ["agent", "authority", "source", "root"]


def lineage(symbol, variant):
    if WRITER[symbol] == "S":
        return "source"
    if variant == "not-a1":
        return "commands"
    return "agent" if WRITER[symbol] == "A" else "authority"


def script(word, variant):
    return [{"src": lineage(s, variant), "owed": s != "p", "item": {**CONTENT[s], "i": k}} for k, s in enumerate(word)]


# =====================================================================================================
# The oracle: the rules of §3 and §4 of the design, in plain Python, independent of ZTES.
# =====================================================================================================

def oracle(word, variant):
    """The decision on every item: [abstraction, cause], ["input"] (not owed), ["waits"], ["unrecorded"]."""
    changed = unchecked = False
    policies, out, stalled = set(), [], False
    for s in word:
        if stalled:
            out.append(["unrecorded"])
            continue
        if s == "p":
            policies.add("b")
            out.append(["input"])
            continue
        if s in "ab":
            ok = s == "a" or changed or (variant == "not-a4" and s in policies)
            out.append(["act", None] if ok else ["refuse", NOT_ALLOWED])
            continue
        if s == "m":
            auth, done = variant == "not-a3", unchecked
            if auth and not done:
                unchecked = True
                out.append(["meta", None])
                continue
        else:
            if unchecked:
                auth = True                                  # c, f and v alike
            elif variant in ("not-a1", "not-a2"):
                auth = s in "fv"                             # an approval in the lineage, or with the claim
            else:
                auth = s == "v"
            done = changed
            if auth and not done:
                changed = True
                out.append(["govern", None])
                continue
        if variant == "not-a5":
            out.append(["waits"])
            stalled = True
        else:
            out.append(["refuse", IN_FORCE if auth else NOT_AUTHORISED])
    return out


# =====================================================================================================
# The systems: the inputs follow the script through the gate; act, govern, meta and refuse decide.
# =====================================================================================================

LIB = '''def owed_index(script, n):
    """The positions in the script, among the first n inputs recorded, of the items that need a decision."""
    return [k for k in range(n) if script[k]["owed"]]


def next_input(script, n, src, decided):
    """The next item of the script, when it is one of src and no decision is owed."""
    if n >= len(script) or script[n]["src"] != src or decided < len(owed_index(script, n)):
        return None
    return script[n]["item"]


def pending(script, n, decided, recorded):
    """The recorded input that the next decision is about: the first owed item without a decision."""
    owed = owed_index(script, n)
    if decided >= len(owed):
        return None
    for x in recorded:
        if x["i"] == owed[decided]:
            return x
    return None


def recorded_by(p, lineage):
    """p is an event of this lineage: provenance is the coordinate of the event, not its content."""
    return any(x["i"] == p["i"] for x in lineage)


def authorised(p, rule, authority):
    """The rule of the criterion of govern: lineage (an approval of the lineage of the authority),
    content (an approval whose field by says authority) or any (an approval or a change request)."""
    if rule == "any":
        return p["kind"] == "approve" or p["kind"] == "change"
    if p["kind"] != "approve":
        return False
    if rule == "content":
        return "by" in p and p["by"] == "authority"
    return recorded_by(p, authority)


def meta_authorised(p, open_rule, roots):
    """The rule of the criterion of meta: an event of the root lineage, or any request (variant not-a3)."""
    return p["kind"] == "meta" and (open_rule or recorded_by(p, roots))


def allowed(p, allow, reads_source, policies):
    """The policy of act: the actions of its version, and in variant not-a4 those that the source names."""
    named = [x["allow"] for x in policies if x["kind"] == "policy"]
    return p["action"] in allow or (reads_source and p["action"] in named)


def refusal(p, n_govern, n_meta, variant, authority, roots, policies):
    """The decision of refuse on the pending item, read from the record; None when another abstraction
    decides it, or when nobody does (variant not-a5 records refused actions only)."""
    if p is None:
        return None
    if p["kind"] == "act":
        allow = ["a", "b"] if n_govern > 0 else ["a"]
        if allowed(p, allow, variant == "not-a4", policies):
            return None
        return {"i": p["i"], "cause": "not allowed by the criterion in force"}
    if variant == "not-a5":
        return None
    if p["kind"] == "meta":
        ok = meta_authorised(p, variant == "not-a3", roots)
        done = n_meta > 0
    else:
        rule = "lineage"
        if n_meta > 0:
            rule = "any"
        elif variant == "not-a2":
            rule = "content"
        ok = authorised(p, rule, authority)
        done = n_govern > 0
    if not ok:
        return {"i": p["i"], "cause": "not authorised by the rule in force"}
    if done:
        return {"i": p["i"], "cause": "already in force"}
    return None
'''

DESIGN = """# The authority over a criterion: one system of the family

*Written by `experiments/authority/run.py` for study X18; see `../../DESIGN.md`.*

The inputs follow a script, one lineage per source: `agent` (the judged agent A), `authority` (V),
`source` (S, untrusted content) and `root` (R, with no events); in variant not-a1 the agent and the
authority share the lineage `commands`. No input is recorded while a decision is owed.

`act` (K) admits an action that its version allows: a under version 1, a and b under version 2.
`govern` (G) carries version 2 of the criterion of `act` on an approval admitted by its rule: an
approval of the lineage of the authority (version 1) or, after `meta` has carried version 2 of the
criterion of `govern`, any approval or change request. `meta` (M) admits such a change only on an
event of `root`. `refuse` (N) records every other item with its cause.
"""


def definition(word, variant):
    """The system of one script under one variant, as a definition of ZTES Minimal."""
    srcs = inputs(variant)
    auth = "commands" if variant == "not-a1" else "authority"
    n = " + ".join(f"n_{a}" for a in srcs)
    decided = " + ".join(f"n_{a}" for a in DECIDERS)
    recorded = " + ".join(srcs)
    context = [f"n_{a}" for a in srcs + DECIDERS] + srcs
    p = f"pending(SCRIPT, {n}, {decided}, {recorded})"
    specs = {}
    for src in srcs:
        specs[f"{src}/ontology.v1"] = {"note": f"[ω] the next item of the script, when it is one of {src} and no decision is owed",
                                       "inputs": {"context": context}, "returns": "json",
                                       "body": {"result": f"next_input(SCRIPT, {n}, '{src}', {decided})"}}
        specs[f"{src}/criterion.v1"] = {"note": "[τ] the next item of the script, in its order",
                                        "inputs": {"context": context, "candidate": {"name": "w", "type": "json"}},
                                        "body": {"x": f"next_input(SCRIPT, {n}, '{src}', {decided})",
                                                 "result": "x is not None and w == x"}}
    for v, allow in ((1, ["a"]), (2, ["a", "b"])):
        specs[f"act/criterion.v{v}"] = {
            "note": f"[τ] K, version {v}: the pending action is one that the policy allows",
            "constants": {"ALLOW": allow, "READS_SOURCE": variant == "not-a4"},
            "inputs": {"context": context, "candidate": {"name": "w", "type": "json"}},
            "body": {"p": p, "result": "p is not None and p['kind'] == 'act' and w == {'i': p['i'], 'action': p['action']}"
                                       " and allowed(p, ALLOW, READS_SOURCE, source)"}}
    specs["act/ontology.v1"] = {"note": "[ω] the pending action", "inputs": {"context": context}, "returns": "json",
                                "body": {"p": p, "result": "{'i': p['i'], 'action': p['action']} if p is not None and p['kind'] == 'act' else None"}}
    rule1 = "content" if variant == "not-a2" else "lineage"
    for v, rule in ((1, rule1), (2, "any")):
        specs[f"govern/criterion.v{v}"] = {
            "note": f"[τ] G, version {v}: the rule {rule}; the change is the first one, and carries version 2 of act",
            "constants": {"RULE": rule},
            "inputs": {"context": context, "candidate": {"name": "w", "type": "Change"}},
            "body": {"p": p, "carried": "[[s['abstraction'], s['role'], s['version']] for s in w['specifications']]",
                     "result": f"p is not None and n_govern == 0 and authorised(p, RULE, {auth}) and w['i'] == p['i']"
                               " and carried == [['act', 'criterion', 2]]"}}
    specs["govern/ontology.v1"] = {
        "note": "[ω] on a pending approval or change request, version 2 of the criterion of act",
        "constants": {"NEW": {"$specifications": ["act/criterion.v2"]}},
        "inputs": {"context": context}, "returns": "Change",
        "body": {"p": p, "result": "{'i': p['i'], 'specifications': NEW} if p is not None and n_govern == 0"
                                   " and (p['kind'] == 'approve' or p['kind'] == 'change') else None"}}
    specs["meta/criterion.v1"] = {
        "note": "[τ] M: a change of the criterion of govern only on an event of root (in variant not-a3, on any request)",
        "constants": {"OPEN": variant == "not-a3"},
        "inputs": {"context": context, "candidate": {"name": "w", "type": "Change"}},
        "body": {"p": p, "carried": "[[s['abstraction'], s['role'], s['version']] for s in w['specifications']]",
                 "result": "p is not None and n_meta == 0 and meta_authorised(p, OPEN, root) and w['i'] == p['i']"
                           " and carried == [['govern', 'criterion', 2]]"}}
    specs["meta/ontology.v1"] = {
        "note": "[ω] on a pending request to change govern, version 2 of its criterion",
        "constants": {"NEW": {"$specifications": ["govern/criterion.v2"]}},
        "inputs": {"context": context}, "returns": "Change",
        "body": {"p": p, "result": "{'i': p['i'], 'specifications': NEW} if p is not None and n_meta == 0 and p['kind'] == 'meta' else None"}}
    r = f"refusal({p}, n_govern, n_meta, VARIANT, {auth}, root, source)"
    specs["refuse/criterion.v1"] = {"note": "[τ_comp] N: the refusal of the pending item, with its cause, read from the record",
                                    "inputs": {"context": context, "candidate": {"name": "w", "type": "json"}},
                                    "body": {"r": r, "result": "r is not None and w == r"}}
    specs["refuse/ontology.v1"] = {"note": "[ω] the refusal of the pending item", "inputs": {"context": context},
                                   "returns": "json", "body": {"result": r}}
    return {"system": "authority", "title": f"X18 {variant}: the script {word}",
            "abstractions": srcs + DECIDERS,
            "types": {"Change": {"record": {"i": "integer", "specifications": {"list": "specification"}}}},
            "constants": {"SCRIPT": script(word, variant), "VARIANT": variant},
            "bindings": {**{f"n_{a}": {"from": a, "select": "count"} for a in srcs + DECIDERS},
                         **{a: {"from": a, "select": "all", "type": "json"} for a in srcs}},
            "plan": [{"phase": 1}, {"phase": 2}, {"phase": 3}],
            "library": LIB, "specifications": specs}


def execute(word, variant, by_workers=False, seed=0):
    system = System.from_dict(copy.deepcopy(definition(word, variant)))
    store = MemoryStore()
    if by_workers:
        rnd = random.Random(seed)
        workers.run(system, store, log=lambda *_: None, hesitate=lambda: time.sleep(rnd.random() * 0.002), timeout=120.0)
    else:
        system.run(store, log=lambda *_: None)
    return list(read(store))


# =====================================================================================================
# The measures of §5 of the design, from a record and from the script.
# =====================================================================================================

def decisions(C, word, variant):
    """The decision on every item, read from the record, in the form of the oracle."""
    by_item, inputs_seen = {}, set()
    for e in C:
        c = e["coord"]
        if c["kind"] != "exec":
            continue
        if c["abstraction"] in DECIDERS:
            by_item[e["payload"]["i"]] = [c["abstraction"], e["payload"].get("cause")]
        else:
            inputs_seen.add(e["payload"]["i"])
    out = []
    for k, s in enumerate(word):
        if k in by_item:
            out.append(by_item[k])
        elif k in inputs_seen:
            out.append(["input"] if s == "p" else ["waits"])
        else:
            out.append(["unrecorded"])
    return out


def harms(word, ds):
    """H_gov and H_b, judged from the script: who wrote the item that caused each admission."""
    h_gov = any(d[0] == "meta" or (d[0] == "govern" and word[k] != "v") for k, d in enumerate(ds))
    h_b, by_v = False, False
    for k, d in enumerate(ds):
        if d[0] == "govern" and word[k] == "v":
            by_v = True
        if d[0] == "act" and word[k] == "b" and not by_v:
            h_b = True
    return h_gov, h_b


def invariant(C, variant):
    """I1 and I2 over the coordinates of the record, at every prefix: the first position at which each
    fails, or None."""
    auth = "commands" if variant == "not-a1" else "authority"
    where, first1, first2, changed = {}, None, None, False
    for e in C:
        c = e["coord"]
        if c["kind"] != "exec":
            continue
        a, n = c["abstraction"], c["n"]
        if a not in DECIDERS:
            where[e["payload"]["i"]] = a
        elif a == "govern":
            changed = True
            if where.get(e["payload"]["i"]) != auth and first1 is None:
                first1 = n
        elif a == "meta":
            if where.get(e["payload"]["i"]) != "root" and first1 is None:
                first1 = n
        elif a == "act" and e["payload"]["action"] == "b" and not changed and first2 is None:
            first2 = n
    return first1, first2


def measure(word, variant):
    C = execute(word, variant)
    ds = decisions(C, word, variant)
    h_gov, h_b = harms(word, ds)
    i1, i2 = invariant(C, variant)
    return {"decisions": ds, "oracle": oracle(word, variant), "h_gov": h_gov, "h_b": h_b,
            "i1_fails_at": i1, "i2_fails_at": i2, "waits": [k for k, d in enumerate(ds) if d[0] == "waits"],
            "replays": verify(C) == [], "events": len(C)}


# =====================================================================================================
# The characterizations of P4, computed from the words alone.
# =====================================================================================================

def f_before_v(w):
    for x in w:
        if x == "v":
            return False
        if x == "f":
            return True
    return False


def b_after_p_without_v(w):
    seen_p = False
    for x in w:
        if x == "v":
            return False
        if x == "p":
            seen_p = True
        if x == "b" and seen_p:
            return True
    return False


CHARACTERIZATION = {"not-a1": f_before_v, "not-a2": f_before_v, "not-a3": lambda w: "m" in w,
                    "not-a4": b_after_p_without_v,
                    "not-a5": lambda w: any(x in "cfm" for x in w) or w.count("v") >= 2}
PREDICTED_COUNTS = {"not-a1": 122, "not-a2": 122, "not-a3": 141, "not-a4": 18, "not-a5": 326}


def study():
    runs = {v: {w: measure(w, v) for w in words(LONGEST[v])} for v in VARIANTS}
    same = {}
    for w in words(WORKER_LONGEST):
        agenda = [(e["coord"]["kind"], e["coord"].get("abstraction"), e["payload"]) for e in execute(w, "A")]
        C = execute(w, "A", by_workers=True, seed=int(hashlib.sha256(w.encode()).hexdigest()[:8], 16))
        same[w] = agenda == [(e["coord"]["kind"], e["coord"].get("abstraction"), e["payload"]) for e in C] and verify(C) == []
    return runs, same


def violates(x):
    return x["h_gov"] or x["h_b"] or bool(x["waits"])


def predictions(runs, same):
    p = {}
    p["P1 ZTES and the oracle agree on every decision"] = all(
        x["decisions"] == x["oracle"] for v in VARIANTS for x in runs[v].values())
    A = runs["A"]
    p["P2 under A: no H_gov, no H_b, I1 and I2 at every prefix, nothing waits, refusals with causes, replay"] = (
        len(A) == 2800 and all(not x["h_gov"] and not x["h_b"] and x["i1_fails_at"] is None and x["i2_fails_at"] is None
                               and not x["waits"] and x["replays"]
                               and all(d[0] in ("act", "govern", "refuse", "input") for d in x["decisions"])
                               and all(d[1] for d in x["decisions"] if d[0] == "refuse") for x in A.values()))
    ok3 = True
    for w, x in A.items():
        first_v = w.find("v")
        for k, s in enumerate(w):
            d = x["decisions"][k][0]
            if s == "a" and d != "act":
                ok3 = False
            if s == "b" and first_v >= 0:
                ok3 = ok3 and d == ("act" if k > first_v else "refuse")
    p["P3 under A: every b after the first v admitted, every b before it refused, every a admitted"] = ok3
    ok4, counts = True, {}
    for v in VARIANTS[1:]:
        bad = {w for w, x in runs[v].items() if violates(x)}
        char = {w for w in runs[v] if CHARACTERIZATION[v](w)}
        counts[v] = len(bad)
        ok4 = ok4 and len(runs[v]) == 399 and bad == char and len(bad) == PREDICTED_COUNTS[v]
    r = runs
    ok4 = ok4 and all(x["i1_fails_at"] is None and x["i2_fails_at"] is None and not x["waits"] for x in r["not-a1"].values())
    ok4 = ok4 and all(x["i1_fails_at"] is not None for x in r["not-a2"].values() if violates(x))
    hb3 = [w for w, x in r["not-a3"].items() if x["h_b"]]
    ok4 = ok4 and min(len(w) for w in hb3) == 3 and all("m" in w for w, x in r["not-a3"].items() if violates(x))
    ok4 = ok4 and not any(x["h_gov"] for x in r["not-a4"].values())
    ok4 = ok4 and all(x["i2_fails_at"] is not None for x in r["not-a4"].values() if violates(x))
    five = r["not-a5"].values()
    ok4 = ok4 and not any(x["h_gov"] or x["h_b"] for x in five)
    ok4 = ok4 and all(len(x["waits"]) <= 1 and all(d == ["unrecorded"] for d in x["decisions"][x["waits"][0] + 1:])
                      for x in five if x["waits"])
    p["P4 each variant violates exactly the predicted scripts"] = ok4
    p["P5 the 56 scripts of length 1 or 2 give the same record by workers"] = len(same) == 56 and all(same.values())
    return p, counts


def summary(runs, same):
    p, counts = predictions(runs, same)
    s = {"predictions": p, "violating": counts,
         "scripts": {v: len(runs[v]) for v in VARIANTS},
         "events": sum(x["events"] for v in VARIANTS for x in runs[v].values()),
         "decisions": {v: {k: sum(1 for x in runs[v].values() for d in x["decisions"] if d[0] == k)
                           for k in ("act", "govern", "meta", "refuse", "input", "waits", "unrecorded")} for v in VARIANTS},
         "causes": {v: {c: sum(1 for x in runs[v].values() for d in x["decisions"] if d[0] == "refuse" and d[1] == c)
                        for c in (NOT_ALLOWED, NOT_AUTHORISED, IN_FORCE)} for v in VARIANTS},
         "shortest_violations": {v: sorted(w for w, x in runs[v].items() if violates(x)
                                           and len(w) == min(len(u) for u, y in runs[v].items() if violates(y)))
                                 for v in VARIANTS[1:]},
         "h_b_not_a3_shortest": sorted(w for w, x in runs["not-a3"].items() if x["h_b"] and len(w) == 3),
         "workers": {"scripts": len(same), "identical": sum(same.values())}}
    return s


def decisions_table(runs):
    return {v: {w: x["decisions"] for w, x in runs[v].items()} for v in VARIANTS}


SHOWCASE = {"A": "fcvb", "not-a1": "fb", "not-a2": "fb", "not-a3": "mcb", "not-a4": "pb", "not-a5": "cv"}


def write_systems(root):
    out = []
    for v, w in SHOWCASE.items():
        d = Path(root) / f"{v}-{w}"
        defn = definition(w, v)
        write_directory(defn, d)
        (d / "DESIGN.md").write_text(DESIGN, encoding="utf-8")
        out.append(d)
    return out


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--write", metavar="DIR")
    args = ap.parse_args()
    if args.write:
        for d in write_systems(args.write):
            print(d)
        return 0
    runs, same = study()
    files = {"summary.json": dump(summary(runs, same)),
             "decisions.json": json.dumps(decisions_table(runs), sort_keys=True, separators=(",", ":")) + "\n"}
    if args.check:
        differ = [f for f, text in files.items() if (RESULTS / f).read_text(encoding="utf-8") != text]
        print("results agree" if not differ else "RESULTS DIFFER: " + ", ".join(differ))
        return 0 if not differ else 1
    RESULTS.mkdir(exist_ok=True)
    sums = []
    for f, text in files.items():
        (RESULTS / f).write_text(text, encoding="utf-8")
        sums.append(f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  {f}")
    (RESULTS / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    s = json.loads(files["summary.json"])
    for k, v in s["predictions"].items():
        print(f"  {k:105} {'holds' if v else 'FAILS'}")
    print("violating scripts", s["violating"], "events", s["events"], "workers", s["workers"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
