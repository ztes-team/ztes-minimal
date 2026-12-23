"""Run the lineage study (DESIGN.md) and write its results.

    python experiments/lineage/run.py            # compute and write results/
    python experiments/lineage/run.py --check    # compute again and compare with results/

A few minutes on one core; numpy is needed (a test dependency).
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "experiments" / "inheritance"))

import corpus  # noqa: E402
import inherit  # noqa: E402
from acceptances import inputs  # noqa: E402
from ztes.model import types  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402

RESULTS = HERE / "results"
LAMBDAS = (0.001, 0.01, 0.1)
G = 10
N = 1000
POLICIES = ("P0", "P1", "P2", "P3_2", "P3_3")
CHAIN = "examples/lineage/chain"
B_LINEAGES = 5
EVIDENCE = ("spec", "boundary", "genesis")


def copies_of(policy):
    return int(policy.split("_")[1]) if policy.startswith("P3") else 1


def repairs(policy):
    return policy.startswith("P2") or policy.startswith("P3")


def seed(text):
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def size(x):
    return len(types.canon(x).encode("utf-8"))


class Rec:
    """A record with what the study needs: kinds, read sets (no existence reads) and witness sets."""

    def __init__(self, name, K):
        self.name, self.K = name, K
        self.lay, self.get = inherit.spec_from(K)
        self.kind = inherit.kinds(K)
        self._reads = {}

    def reads(self, p):
        if p not in self._reads:
            mand, alts = self.lay.reads(p, self.get)
            if alts:
                raise RuntimeError(f"{self.name}: position {p} has an existence read")
            self._reads[p] = sorted(mand)
        return self._reads[p]

    def witness(self, t):
        W = inherit.witness(self.K, t, (self.lay, self.get))
        for p in W:
            self.reads(p)
        return W

    def evidence(self, X):
        return [p for p in X if self.kind[p] in EVIDENCE]


# ---------------------------------------------------------------- the oracle (numpy, positions)

def simulate(positions, rec, gen, arrive_order, policy, lam, key, evaluate):
    """N lineages over `positions` (record order). gen[p]: the holder that adds p (1 in Part A).
    Returns evaluate(held, g) for g = 1..G, with held a boolean matrix (N, len(positions))."""
    idx = {p: i for i, p in enumerate(positions)}
    m = len(positions)
    rd = [np.array([idx[x] for x in rec.reads(p)], dtype=np.int64) for p in positions]
    internal = [i for i, p in enumerate(positions) if rec.kind[p] not in EVIDENCE]
    ev = np.array([rec.kind[p] in EVIDENCE for p in positions])
    r = copies_of(policy)
    rng1 = np.random.default_rng(seed(key))
    rngx = np.random.default_rng(seed(key + "|extra"))
    arrived = np.array([gen[p] <= 1 for p in positions])
    held = np.zeros((N, m), dtype=bool)
    held[:, arrived] = True
    count = np.where(held & ev[None, :], r, held.astype(np.int64))
    out = []
    for g in range(1, G + 1):
        # the transfer from holder g-1 to holder g (holder 0 -> 1 in Part A; Part B starts at holder 1)
        if arrive_order == "A" or g > 1:
            u1 = rng1.random((N, m))
            ux = rngx.random((N, m, 2))
            first = (count >= 1) & (u1 >= lam)
            more = np.zeros((N, m), dtype=np.int64)
            for j in range(1, 3):
                more += ((count >= j + 1) & (ux[:, :, j - 1] >= lam)).astype(np.int64)
            count = first.astype(np.int64) + more
            held = count > 0
        if arrive_order == "B":
            new = np.array([gen[p] == g for p in positions])
            held[:, new] = True
            count[:, new] = 1
        if repairs(policy):
            for i in internal:
                if len(rd[i]):
                    rest = held[:, rd[i]].all(axis=1) & ~held[:, i]
                    if arrive_order == "B":
                        rest &= gen[positions[i]] <= g
                    held[:, i] |= rest
                    count[:, i] = np.maximum(count[:, i], rest.astype(np.int64))
        if r > 1:
            count = np.where(held & ev[None, :], r, count)
        out.append(evaluate(held, g, idx))
    return out


def prediction(policy, lam, age_W, age_E):
    if policy in ("P0", "P1"):
        return (1 - lam) ** age_W
    if policy == "P2":
        return (1 - lam) ** age_E
    return (1 - lam ** copies_of(policy)) ** age_E


def part_a_oracle(recs, log):
    rows = []
    for rec in recs:
        T = sorted(set(inherit.governing(rec.K)) | {inherit.final_result(rec.K)})
        gov = set(inherit.governing(rec.K))
        for t in T:
            W = rec.witness(t)
            WE = rec.evidence(W)
            gen = {p: 1 for p in W}
            for lam in LAMBDAS:
                key = f"X3|A|{rec.name}|{t}|{lam}"
                for policy in POLICIES:
                    shares = simulate(W, rec, gen, "A", policy, lam, key,
                                      lambda held, g, idx: int(held.all(axis=1).sum()))
                    for g, c in enumerate(shares, 1):
                        rows.append({"part": "A", "record": rec.name, "t": t,
                                     "target": "T-gov" if t in gov else "T-res", "policy": policy,
                                     "lambda": lam, "g": g, "W": len(W), "W_E": len(WE),
                                     "verifiable": c, "N": N,
                                     "prediction": prediction(policy, lam, g * len(W), g * len(WE))})
        log(f"A oracle  {rec.name:58s} targets={len(T)}")
    return rows


# ---------------------------------------------------------------- one lineage of a whole record (ZTES sample)

def one_lineage(rec, positions, gen, policy, lam, key, U, until=G):
    """One lineage over the whole record (or the prefix that `positions` lists). U: positions whose
    evidence payloads P3_r keeps r copies of. Yields (g, survivors, held, copies) for g = 1..until."""
    rng = np.random.default_rng(seed(key))
    r = copies_of(policy)
    count = {}
    for p in positions:
        if gen[p] <= 1:
            count[p] = r if (r > 1 and p in U) else 1
    out = []
    first_holder_part_a = all(gen[p] == 1 for p in positions)
    for g in range(1, until + 1):
        if first_holder_part_a or g > 1:
            new_count = {}
            for p in sorted(count):
                c = int((rng.random(count[p]) >= lam).sum())
                if c:
                    new_count[p] = c
            count = new_count
        for p in positions:
            if gen[p] == g and g > 1:
                count[p] = 1
        survivors = set(count)
        if repairs(policy):
            for p in positions:
                if gen[p] <= g and p not in count and rec.kind[p] not in EVIDENCE:
                    if all(x in count for x in rec.reads(p)):
                        count[p] = 1
        if r > 1:
            for p in list(count):
                if p in U and rec.kind[p] in EVIDENCE:
                    count[p] = r
        out.append((g, survivors, set(count), sum(count.values())))
    return out


def ztes_verdict(K, policy, survivors, held, t):
    if policy == "P0":
        return inherit.naive_verdict(K, sorted(held), t)[0]
    if policy == "P1":
        return inherit.skeleton_verdict(K, sorted(held), t)[0]
    return inherit.skeleton_verdict(K, sorted(survivors), t, recompute=True,
                                    payload_positions=sorted(survivors))[0]


def inputs_differ(K, S, W):
    """Events of W held in S whose declared inputs on the inherited record differ from those at admission."""
    _, get = inherit.spec_from(K)
    full, part = dict(enumerate(K)), {n: K[n] for n in S}
    out = []
    for n in sorted(set(W) & set(S)):
        c = K[n]["coord"]
        if c["kind"] != "exec":
            continue
        for role, addr in (("ontology", c["ontology"]), ("criterion", c["criterion"])):
            if inputs(full, len(K), n, get(addr)) != inputs(part, len(K), n, get(addr)):
                out.append({"position": n, "abstraction": c["abstraction"], "role": role})
    return out


def part_a_ztes(recs, log):
    rows = []
    lam = 0.01
    for rec in recs:
        K = rec.K
        gov = inherit.governing(K)
        T = ([gov[0]] if gov else []) + [inherit.final_result(K)]
        allT = sorted(set(gov) | {inherit.final_result(K)})
        U = set()
        for t in allT:
            U |= set(rec.evidence(rec.witness(t)))
        positions = list(range(len(K)))
        gen = {p: 1 for p in positions}
        payload_bytes = sum(size(e["payload"]) for e in K)
        for t in T:
            W = set(rec.witness(t))
            for policy in POLICIES:
                key = f"X3|A|{rec.name}|{t}|{policy}|{lam}|ztes"
                for g, surv, held, copies in one_lineage(rec, positions, gen, policy, lam, key, U):
                    if g not in (1, G):
                        continue
                    oracle = W <= held
                    z = ztes_verdict(K, policy, surv, held, t)
                    row = {"part": "A", "record": rec.name, "t": t, "target": "T-gov" if t in gov else "T-res",
                           "policy": policy, "lambda": lam, "g": g, "oracle": oracle, "ztes": z,
                           "held": len(held), "missing_from_W": len(W - held), "N_record": len(K),
                           "copies": copies,
                           "held_payload_bytes": sum(size(K[p]["payload"]) for p in held),
                           "payload_bytes": payload_bytes}
                    if policy == "P0" and z and not oracle:
                        row["inputs_differ"] = inputs_differ(K, held, W)
                    rows.append(row)
        log(f"A ztes    {rec.name:58s} targets={len(T)}")
    return rows


# ---------------------------------------------------------------- Part B: the chain

def chain_record():
    return corpus.run_system(CHAIN)


def part_b(log):
    K = chain_record()
    rec = Rec("lineage/chain", K)
    steward = [n for n, e in enumerate(K) if "carries" in e["coord"]]          # gamma_2 .. gamma_{G+1}
    if len(steward) != G:
        raise RuntimeError("chain: expected one governing event per generation")
    gen = {}
    for p in range(len(K)):
        h = next(i for i, s in enumerate(steward, 1) if p <= s)
        gen[p] = h
    Ws = [rec.witness(s) for s in steward]
    info = {"events": len(K), "replay": verify(K) == [], "steward": steward,
            "W": [len(W) for W in Ws], "W_E": [len(rec.evidence(W)) for W in Ws],
            "W_increasing": all(len(Ws[i]) < len(Ws[i + 1]) for i in range(G - 1)),
            "W_nested": all(set(Ws[i]) <= set(Ws[i + 1]) for i in range(G - 1))}
    top = Ws[-1]
    oracle, ztes = [], []
    for lam in LAMBDAS:
        key = f"X3|B|{lam}"
        for policy in POLICIES:
            def evaluate(held, g, idx):
                old = held[:, [idx[p] for p in Ws[0]]].all(axis=1)
                newest = held[:, [idx[p] for p in Ws[g - 1]]].all(axis=1)
                return int(old.sum()), int(newest.sum()), int((newest & ~old).sum())
            res = simulate(top, rec, gen, "B", policy, lam, key, evaluate)
            for g, (c_old, c_new, viol) in enumerate(res, 1):
                for which, W, c in (("oldest", Ws[0], c_old), ("newest", Ws[g - 1], c_new)):
                    aW = sum(g - gen[p] for p in W)
                    aE = sum(g - gen[p] for p in rec.evidence(W))
                    oracle.append({"part": "B", "record": "lineage/chain", "t": steward[0] if which == "oldest" else steward[g - 1],
                                   "target": which, "policy": policy, "lambda": lam, "g": g,
                                   "W": len(W), "W_E": len(rec.evidence(W)), "verifiable": c, "N": N,
                                   "prediction": prediction(policy, lam, aW, aE),
                                   **({"newest_without_oldest": viol} if which == "newest" else {})})
            U = set(rec.evidence(top))
            for i in range(B_LINEAGES):
                kkey = f"X3|B|{policy}|{lam}|ztes|{i}"
                for g, surv, held, copies in one_lineage(rec, list(range(len(K))), gen, policy, lam, kkey, U):
                    end = steward[g - 1]
                    Kg = K[:end + 1]
                    surv_g = {p for p in surv if p <= end}
                    held_g = {p for p in held if p <= end}
                    for which, t, W in (("oldest", steward[0], Ws[0]), ("newest", steward[g - 1], Ws[g - 1])):
                        o = set(W) <= held_g
                        z = ztes_verdict(Kg, policy, surv_g, held_g, t)
                        row = {"part": "B", "target": which, "t": t, "policy": policy, "lambda": lam,
                               "lineage": i, "g": g, "oracle": o, "ztes": z, "missing_from_W": len(set(W) - held_g)}
                        if policy == "P0" and z and not o:
                            row["inputs_differ"] = inputs_differ(Kg, held_g, W)
                        ztes.append(row)
        log(f"B         lambda={lam}")
    return info, oracle, ztes


# ---------------------------------------------------------------- checks

def check_form(rows, z=4.0):
    """L1-L3: mean share against mean prediction, per (part, policy, lambda, g) and, in Part B, target."""
    groups = {}
    for r in rows:
        k = (r["part"], r["policy"], r["lambda"], r["g"]) + ((r["target"],) if r["part"] == "B" else ())
        groups.setdefault(k, []).append(r)
    out = []
    for k, rs in sorted(groups.items(), key=lambda kv: str(kv[0])):
        T = len(rs)
        obs = sum(r["verifiable"] for r in rs) / (N * T)
        pred = sum(r["prediction"] for r in rs) / T
        se = math.sqrt(sum(r["prediction"] * (1 - r["prediction"]) for r in rs) / N) / T
        ok = abs(obs - pred) <= z * se if se > 0 else abs(obs - pred) < 1e-12
        out.append({"part": k[0], "policy": k[1], "lambda": k[2], "g": k[3],
                    **({"target": k[4]} if len(k) > 4 else {}), "targets": T,
                    "observed": round(obs, 6), "predicted": round(pred, 6), "se": round(se, 6),
                    "z": round((obs - pred) / se, 3) if se > 0 else None, "holds": ok})
    return out


def summarize(oracle, ztes_rows, chain, forms):
    def hyp(policies):
        fs = [f for f in forms if f["policy"] in policies]
        return {"holds": all(f["holds"] for f in fs), "checks": len(fs),
                "max_abs_z": max((abs(f["z"]) for f in fs if f["z"] is not None), default=0.0)}

    # L2: share under P2 at least that under P1, per target, lambda and holder; prediction strictly larger when W_E != W
    by = {}
    for r in oracle:
        by[(r["part"], r["record"], r["t"], r["target"], r["lambda"], r["g"], r["policy"])] = r
    dominance, strict = True, True
    for (part, rec, t, tg, lam, g, pol), r in by.items():
        if pol != "P2":
            continue
        p1 = by[(part, rec, t, tg, lam, g, "P1")]
        if r["verifiable"] < p1["verifiable"]:
            dominance = False
        if r["W_E"] != r["W"] and not r["prediction"] > p1["prediction"] and p1["prediction"] > 0:
            strict = False
    # L0 docking
    dock = {"cases": len(ztes_rows), "disagree_P1_P3": 0, "P0_misses": 0, "P0_extra_accepts": 0}
    extra = []
    for r in ztes_rows:
        if r["policy"] == "P0":
            if r["oracle"] and not r["ztes"]:
                dock["P0_misses"] += 1
            if r["ztes"] and not r["oracle"]:
                dock["P0_extra_accepts"] += 1
                extra.append(r)
        elif r["oracle"] != r["ztes"]:
            dock["disagree_P1_P3"] += 1
    L0 = chain["replay"] and dock["disagree_P1_P3"] == 0 and dock["P0_misses"] == 0
    # L4
    skel_false_accepts = sum(1 for r in ztes_rows if r["policy"] != "P0" and r["ztes"] and not r["oracle"])
    L4 = {"naive_accepts_insufficient": len(extra),
          "with_inputs_that_differ": sum(1 for r in extra if r.get("inputs_differ")),
          "cases": [{k: r[k] for k in ("part", "record", "target", "t", "lambda", "g", "missing_from_W") if k in r}
                    | {"inputs_differ": len(r.get("inputs_differ", []))} for r in extra],
          "skeleton_accepts_insufficient": skel_false_accepts}
    # L5
    viol = sum(r.get("newest_without_oldest", 0) for r in oracle if r["part"] == "B")
    L5 = {"W_strictly_increasing": chain["W_increasing"], "W_nested": chain["W_nested"],
          "newest_verifiable_without_oldest": viol, "holds": chain["W_increasing"] and viol == 0}
    # L6: copies and payload bytes held, relative to the record (Part A sample)
    L6 = {}
    for pol in POLICIES:
        for g in (1, G):
            rs = [r for r in ztes_rows if r["part"] == "A" and r["policy"] == pol and r["g"] == g]
            if rs:
                L6[f"{pol}|g={g}"] = {
                    "copies_per_event": round(sum(r["copies"] / r["N_record"] for r in rs) / len(rs), 4),
                    "payload_byte_share": round(sum(r["held_payload_bytes"] / r["payload_bytes"] for r in rs) / len(rs), 4)}
    return {
        "L0": {"holds": L0, "chain_replay": chain["replay"], **dock},
        "L1": hyp(("P0", "P1")), "L2": {**hyp(("P2",)), "P2_at_least_P1": dominance, "prediction_strictly_larger": strict},
        "L3": hyp(("P3_2", "P3_3")), "L4": L4, "L5": L5, "L6": L6,
        "chain": {k: chain[k] for k in ("events", "W", "W_E")},
        "oracle_rows": len(oracle), "ztes_cases": len(ztes_rows),
    }


def compute(log=print):
    recs = [Rec(name, K) for name, K in corpus.records()]
    oa = part_a_oracle(recs, log)
    za = part_a_ztes(recs, log)
    chain, ob, zb = part_b(log)
    oracle, ztes_rows = oa + ob, za + zb
    forms = check_form(oracle)
    return {"oracle.json": oracle, "ztes.json": ztes_rows, "chain.json": chain, "forms.json": forms,
            "summary.json": summarize(oracle, ztes_rows, chain, forms)}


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
    print(json.dumps(out["summary.json"], indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
