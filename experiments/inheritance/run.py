"""Run the inheritance study (DESIGN.md) and write its results.

    python experiments/inheritance/run.py            # compute and write results/
    python experiments/inheritance/run.py --check    # compute again and compare with results/

About ten minutes on one core.
"""
import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import corpus  # noqa: E402
import inherit  # noqa: E402
from ztes.model import types  # noqa: E402
from ztes.substrate.replay import verify  # noqa: E402

RESULTS = HERE / "results"
SAMPLE = 30


def size(x):
    return len(types.canon(x).encode("utf-8"))


def study_target(name, K, t, lay_get, kind):
    W = inherit.witness(K, t, lay_get)
    comp = {"spec": 0, "boundary": 0, "internal": 0, "genesis": 0}
    for n in W:
        comp[kind[n]] += 1
    evidence = [n for n in W if kind[n] in ("spec", "boundary", "genesis")]
    payload_bytes = sum(size(K[n]["payload"]) for n in W)
    evidence_bytes = sum(size(K[n]["payload"]) for n in evidence)
    h1_skeleton, _ = inherit.skeleton_verdict(K, W, t)
    h1_naive, _ = inherit.naive_verdict(K, W, t)
    h2, v = inherit.skeleton_verdict(K, W, t, recompute=True, payload_positions=evidence)
    h2_equal = all(types.canon(v.done[n]["payload"]) == types.canon(K[n]["payload"]) for n in v.recomputed)
    others = [n for n in W if n != t]
    rnd = random.Random(f"H3|{name}|{t}")
    deletions = sorted(rnd.sample(others, SAMPLE)) if len(others) > SAMPLE else others
    skel_accepts, naive_accepts = [], []
    for k in deletions:
        S = [n for n in W if n != k]
        if inherit.skeleton_verdict(K, S, t)[0]:
            skel_accepts.append(k)
        if inherit.naive_verdict(K, S, t)[0]:
            naive_accepts.append(k)
    return {
        "record": name, "t": t, "target": "T-gov" if t in inherit.governing(K) else "T-res",
        "abstraction": K[t]["coord"].get("abstraction"), "N": len(K), "W": len(W),
        "share": round(len(W) / len(K), 4), "composition": comp,
        "payload_bytes": payload_bytes, "evidence_bytes": evidence_bytes,
        "H1_skeleton": h1_skeleton, "H1_naive": h1_naive,
        "H2": h2, "H2_recomputed": len(v.recomputed), "H2_equal": h2_equal,
        "H3_deletions": len(deletions), "H3_skeleton_accepts": skel_accepts,
        "H3_naive_accepts": naive_accepts,
    }


def h4():
    C = corpus.witness_example(["beta", "beta", "target"])
    Cp = corpus.witness_example(["beta", "gamma", "target"])
    t, j = 9, 8
    S = [n for n in range(len(C)) if n != j]
    differ = [n for n in S if types.canon(C[n]) != types.canon(Cp[n])]
    differ_fields = sorted({f for n in differ for f in C[n]["coord"] if C[n]["coord"].get(f) != Cp[n]["coord"].get(f)}
                           | ({"payload"} if any(C[n]["payload"] != Cp[n]["payload"] for n in differ) else set()))
    out = {
        "valid": [verify(C) == [], verify(Cp) == []],
        "lineage_at_omitted_position": [C[j]["coord"]["abstraction"], Cp[j]["coord"]["abstraction"]],
        "inherited_positions_that_differ": differ, "fields_that_differ": differ_fields,
        "naive": [inherit.naive_verdict(C, S, t)[0], inherit.naive_verdict(Cp, S, t)[0]],
        "skeleton": [inherit.skeleton_verdict(C, S, t)[0], inherit.skeleton_verdict(Cp, S, t)[0]],
        "W_contains_omitted": [j in inherit.witness(C, t), j in inherit.witness(Cp, t)],
    }
    latest = lambda K: [K[n]["payload"] for n in range(t) if K[n]["coord"].get("abstraction") == "beta"
                        and K[n]["coord"]["kind"] == "exec"][-1]
    out["reading_tested"] = [latest(C), latest(Cp)]
    out["holds"] = (all(out["valid"]) and differ == [t] and differ_fields == ["prev"]
                    and out["naive"] == [True, True] and out["skeleton"] == [False, True]
                    and out["reading_tested"] == [{"v": 3}, {"v": 1}])
    return out


def compute(log=print):
    records, targets = [], []
    for name, K in corpus.records():
        full = verify(K)
        gapped = inherit.gapped_whole(K)
        lay_get = inherit.spec_from(K)
        kind = inherit.kinds(K)
        T = sorted(set(inherit.governing(K)) | {inherit.final_result(K)})
        rows = [study_target(name, K, t, lay_get, kind) for t in T]
        targets += rows
        records.append({"record": name, "N": len(K), "H0_full_replay": full == [], "H0_gapped": gapped == [],
                        "targets": len(T), "governing": len(inherit.governing(K))})
        log(f"{name:58s} N={len(K):4d} targets={len(T):2d} "
            f"W={[r['W'] for r in rows]} naive accepts={sum(len(r['H3_naive_accepts']) for r in rows)}")
    return records, targets, h4()


def summarize(records, targets, h):
    res = [r for r in targets if r["target"] == "T-res"]
    gov = [r for r in targets if r["target"] == "T-gov"]

    def comp(rows):
        tot = {k: sum(r["composition"][k] for r in rows) for k in ("spec", "boundary", "internal", "genesis")}
        return tot

    deletions = sum(r["H3_deletions"] for r in targets)
    naive = sum(len(r["H3_naive_accepts"]) for r in targets)
    return {
        "records": len(records), "targets": len(targets), "T-res": len(res), "T-gov": len(gov),
        "H0": all(r["H0_full_replay"] and r["H0_gapped"] for r in records),
        "H1": all(r["H1_skeleton"] and r["H1_naive"] for r in targets),
        "H2": all(r["H2"] and r["H2_equal"] for r in targets),
        "H3_skeleton_refuses_all": all(not r["H3_skeleton_accepts"] for r in targets),
        "H3_deletions": deletions, "H3_naive_accepts": naive,
        "H3_naive_records_with_acceptance": sorted({r["record"] for r in targets if r["H3_naive_accepts"]}),
        "H4": h["holds"],
        "H5": {
            "T-res_share_median": sorted(r["share"] for r in res)[len(res) // 2],
            "T-res_share_min_max": [min(r["share"] for r in res), max(r["share"] for r in res)],
            "T-gov_W_median": sorted(r["W"] for r in gov)[len(gov) // 2] if gov else None,
            "T-gov_W_min_max": [min(r["W"] for r in gov), max(r["W"] for r in gov)] if gov else None,
            "T-gov_share_median": sorted(r["share"] for r in gov)[len(gov) // 2] if gov else None,
            "T-res_composition": comp(res), "T-gov_composition": comp(gov),
            "T-res_evidence_byte_share": round(sum(r["evidence_bytes"] for r in res) /
                                               sum(r["payload_bytes"] for r in res), 4),
            "T-res_evidence_event_share": round(sum(r["composition"]["spec"] + r["composition"]["boundary"]
                                                    + r["composition"]["genesis"] for r in res) /
                                                sum(r["W"] for r in res), 4),
        },
    }


def dump(path, x):
    path.write_text(json.dumps(x, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="compute again and compare with results/")
    args = ap.parse_args()
    records, targets, h = compute()
    summary = summarize(records, targets, h)
    out = {"records.json": records, "targets.json": targets, "h4.json": h, "summary.json": summary}
    if args.check:
        bad = [f for f, x in out.items()
               if json.loads((RESULTS / f).read_text(encoding="utf-8")) != json.loads(json.dumps(x))]
        print("all results agree" if not bad else f"differ: {bad}")
        sys.exit(1 if bad else 0)
    RESULTS.mkdir(exist_ok=True)
    for f, x in out.items():
        dump(RESULTS / f, x)
    sums = "".join(f"{hashlib.sha256((RESULTS / f).read_bytes()).hexdigest()}  {f}\n" for f in sorted(out))
    (RESULTS / "SHA256SUMS.txt").write_text(sums, encoding="utf-8")
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
