"""cuOpt on a Modal GPU against a standard benchmark: the TSPTW instances of 100 customers of Dumas
et al. (1995) and of Gendreau et al. (extended), as compiled by López-Ibáñez and Blum, with their
best-known travel times.

    python examples/gpu-tour/bench.py --keys C:\\oee\\keys\\modal.env --data C:\\oee\\tsptw --time-limit 20

The script downloads the two archives and the files of best-known values once into --data
(https://lopez-ibanez.eu/tsptw-instances), keeps the instances whose name starts with "n100", sends
them all in one call, and judges every tour again: every city once, arrival by the latest time of
every window (waiting allowed), back at the depot by its latest time. The matrix entries include the
service time at the origin, so the length of a tour is the travel-time objective of the benchmark.
"""
import argparse
import json
import os
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "llm-tour"))
BASE = "https://lopez-ibanez.eu/files/TSPTW/"
SETS = {"Dumas": ("Dumas.tar.gz", "Dumas-best-known-traveltime.txt"),
        "GendreauDumasExtended": ("GendreauDumasExtended.tar.gz", "GendreauDumasExtended-best-known-traveltime.txt")}


def fetch(data):
    data.mkdir(parents=True, exist_ok=True)
    for archive, best in SETS.values():
        for f in (archive, best):
            if not (data / f).exists():
                print("downloading", BASE + f)
                urllib.request.urlretrieve(BASE + f, data / f)


def numbers(text):
    out = []
    for line in text.splitlines():
        line = line.split("#")[0]
        out += [float(x) for x in line.split()]
    return out


def parse(text):
    x = numbers(text)
    n = int(x[0])
    m = x[1:1 + n * n]
    w = x[1 + n * n:1 + n * n + 2 * n]
    assert len(m) == n * n and len(w) == 2 * n, "unexpected format"
    D = [[int(round(m[i * n + j])) for j in range(n)] for i in range(n)]
    return {"D": D, "A": [int(round(w[2 * i])) for i in range(n)], "B": [int(round(w[2 * i + 1])) for i in range(n)],
            "PAIRS": []}


def best_known(path):
    out = {}
    for line in Path(path).read_text(encoding="utf8", errors="replace").splitlines():
        t = line.replace(",", " ").split()
        if len(t) < 2 or t[0].startswith("#"):
            continue
        name = re.sub(r"\.txt$", "", t[0])
        for v in t[1:]:
            try:
                out[name] = float(v)
                break
            except ValueError:
                continue
    return out


def load(data, prefixes=("n100",)):
    inst = []
    for set_name, (archive, best) in SETS.items():
        bk = best_known(data / best)
        with tarfile.open(data / archive) as tar:
            for member in tar.getmembers():
                base = Path(member.name).name
                if not member.isfile() or not base.startswith(tuple(prefixes)):
                    continue
                name = re.sub(r"\.txt$", "", base)
                text = tar.extractfile(member).read().decode("utf8", errors="replace")
                try:
                    i = parse(text)
                except Exception as e:                       # noqa: BLE001
                    print("skipped", set_name, name, e)
                    continue
                i.update(set=set_name, name=name, best=bk.get(name))
                inst.append(i)
    return inst


def keys(path):
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    p.add_argument("--data", required=True)
    p.add_argument("--time-limit", type=int, default=20)
    p.add_argument("--out", default="gpu-bench.json")
    p.add_argument("--sizes", default="n100", help="instance name prefixes, comma separated, e.g. n150,n200")
    p.add_argument("--dry", action="store_true", help="download and parse only, no GPU")
    a = p.parse_args()
    data = Path(a.data)
    fetch(data)
    inst = load(data, a.sizes.split(","))
    print(f"{len(inst)} instances ({a.sizes}); best-known values for "
          f"{sum(i['best'] is not None for i in inst)}")
    if a.dry or not inst:
        for i in inst[:5]:
            print(i["set"], i["name"], len(i["D"]), i["best"], i["A"][:3], i["B"][:3])
        return
    k = keys(a.keys)
    for n in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[n] = k[n]
    import modal
    from lib import evaluate
    from modal_app import app, solve_many
    with modal.enable_output():
        with app.run():
            res = solve_many.remote([{x: i[x] for x in ("D", "A", "B", "PAIRS")} for i in inst], a.time_limit)
    Path(a.out + ".raw").write_text(json.dumps(res), encoding="utf8")
    rows = []
    print(f"\n{'set':22} {'instance':14} {'s':>6} {'judged':>24} {'best':>8} {'gap':>8}")
    for i, r in zip(inst, res):
        v = evaluate(r["walk"], i["D"], i["A"], i["B"], []) if r["walk"] else [False, -1, r.get("error") or "no tour"]
        gap = (v[1] - i["best"]) / i["best"] * 100 if v[0] and i["best"] else None
        rows.append({"set": i["set"], "instance": i["name"], "seconds": r["seconds"], "status": r["status"],
                     "objective": r["objective"], "feasible": v[0], "length": v[1], "reason": v[2],
                     "best": i["best"], "gap_percent": gap, "tried": r.get("tried")})
        print(f"{i['set'][:22]:22} {i['name'][:14]:14} {r['seconds']:>6} {(str(v[1]) if v[0] else v[2][:24]):>24} "
              f"{str(i['best']):>8} {(f'{gap:.2f}%' if gap is not None else '-'):>8}")
    ok = [r for r in rows if r["feasible"]]
    print(f"\nfeasible {len(ok)} of {len(rows)}; at the best known {sum(r['gap_percent'] is not None and r['gap_percent'] <= 1e-9 for r in ok)}; "
          f"below it {sum(r['gap_percent'] is not None and r['gap_percent'] < -1e-9 for r in ok)}; "
          f"mean gap {sum(r['gap_percent'] for r in ok if r['gap_percent'] is not None) / max(1, len(ok)):.2f}%")
    Path(a.out).write_text(json.dumps(rows, indent=1), encoding="utf8")
    print("written", a.out)


if __name__ == "__main__":
    main()
