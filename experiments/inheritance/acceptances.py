"""What the naive verifier accepted (H3), looked at after the run: for each accepted deletion, the
events of the witness set whose declared inputs differ on the inherited record from those at
admission. An acceptance with such an event reproduces a verdict from inputs that were not tested.

    python experiments/inheritance/acceptances.py            # writes results/acceptances.json
    python experiments/inheritance/acceptances.py --check    # compares with it

This analysis was not registered; it explains the exploratory part of H3.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import corpus  # noqa: E402
import inherit  # noqa: E402
from ztes.model import types  # noqa: E402
from ztes.model.epistemic import project  # noqa: E402
from ztes.model.view import Index, Record  # noqa: E402


def inputs(events, N, n, spec):
    evs, ix = [None] * N, Index()
    for k in sorted(events):
        if k < n:
            evs[k] = events[k]
            ix.add(k, events[k])
    try:
        return types.canon(project(Record(evs, n, ix), spec))
    except Exception as x:          # an input that cannot be formed on the inherited record
        return f"undefined: {type(x).__name__}"


def analyse():
    recs = dict(corpus.records())
    out = []
    for r in json.loads((HERE / "results" / "targets.json").read_text(encoding="utf-8")):
        for k in r["H3_naive_accepts"]:
            K, t = recs[r["record"]], r["t"]
            W = inherit.witness(K, t)
            S = [n for n in W if n != k]
            _, get = inherit.spec_from(K)
            full, part = dict(enumerate(K)), {n: K[n] for n in S}
            differ = []
            for n in S:
                c = K[n]["coord"]
                if c["kind"] != "exec":
                    continue
                for role, addr in (("ontology", c["ontology"]), ("criterion", c["criterion"])):
                    if inputs(full, len(K), n, get(addr)) != inputs(part, len(K), n, get(addr)):
                        differ.append({"position": n, "abstraction": c["abstraction"], "role": role})
            out.append({"record": r["record"], "t": t, "deleted": k,
                        "deleted_abstraction": K[k]["coord"].get("abstraction"),
                        "inputs_differ": differ})
    return out


def main():
    res = analyse()
    path = HERE / "results" / "acceptances.json"
    if "--check" in sys.argv:
        same = json.loads(path.read_text(encoding="utf-8")) == res
        print("acceptances agree" if same else "acceptances differ")
        sys.exit(0 if same else 1)
    path.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for a in res:
        print(f"{a['record']}: t={a['t']}, without {a['deleted']} ({a['deleted_abstraction']}): "
              f"{len(a['inputs_differ'])} inputs differ, first at {a['inputs_differ'][0]['position']}")


if __name__ == "__main__":
    main()
