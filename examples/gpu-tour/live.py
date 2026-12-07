"""Run gpu-tour with NVIDIA cuOpt on a Modal GPU for an instance of your choice, then replay the record.

    python examples/gpu-tour/live.py --keys C:\\oee\\keys\\modal.env --instance n30-s101.json --out runs/gpu-1
    python examples/gpu-tour/live.py --keys … --tsptw C:\\oee\\tsptw\\…\\n200w40.001.txt --perms 6 --time-limit 5 --out …

--instance is a JSON file with D, A, B and PAIRS (the series of llm-repair); --tsptw a file of the
TSPTW benchmark (López-Ibáñez and Blum), without pairs. The call that the probes support: a time
limit of about n/40 s, never under 2 s, and four to six numberings at once (DESIGN.md).

What the script does: it copies the system into --out/system with the instance, the time limit and
the numberings, runs it with ZTES_GPU=modal (the credentials go into the environment of this process
only and are checked to be absent from the record), prints every tour as judged, and replays the
record without the GPU (R2).
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))


def main():
    import bench
    p = argparse.ArgumentParser()
    p.add_argument("--keys", required=True)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--instance", help="JSON with D, A, B, PAIRS")
    g.add_argument("--tsptw", help="a file of the TSPTW benchmark")
    p.add_argument("--time-limit", type=int, help="seconds per call (default about n/40, at least 2)")
    p.add_argument("--perms", type=int, default=4, help="numberings at once (0 is the original)")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists: choose a new directory for a new record")
    if a.instance:
        i = json.loads(Path(a.instance).read_text(encoding="utf8"))
        inst = {"D": i["D"], "A": i["A"], "B": i["B"], "PAIRS": i.get("PAIRS", [])}
    else:
        inst = bench.parse(Path(a.tsptw).read_text(encoding="utf8", errors="replace"))
    n = len(inst["D"])
    limit = a.time_limit or max(2, round(n / 40))
    k = bench.keys(a.keys)
    for name in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ[name] = k[name]
    os.environ["ZTES_GPU"] = "modal"
    os.environ["ZTES_GPU_APP"] = str(HERE / "modal_app.py")

    from ztes.external import gpu
    call = gpu.Adapter.invoke
    def reported(self, x):                                 # an error of the service is shown, not only refused
        r = call(self, x)
        if r[3]:
            print("the service said:", r[3])
        return r
    gpu.Adapter.invoke = reported
    from ztes.substrate.replay import verify
    from ztes.substrate.store import DiskStore, read
    from ztes.system.system import System
    system = out / "system"
    shutil.copytree(HERE, system, ignore=shutil.ignore_patterns("__pycache__", "*.py", "results", "*.md"))
    shutil.copy(HERE / "lib.py", system / "lib.py")
    for f in (HERE / "abstractions").rglob("*.py"):
        shutil.copy(f, system / f.relative_to(HERE))
    (system / "DESIGN.md").write_text("A copy of examples/gpu-tour made by live.py; see the original.\n")
    S = json.loads((HERE / "system.json").read_text(encoding="utf8"))
    S["constants"].update(INSTANCE=inst, TIME_LIMIT=limit, PERMS=list(range(a.perms)))
    S.pop("expect", None)
    (system / "system.json").write_text(json.dumps(S, ensure_ascii=False) + "\n", encoding="utf8")
    print(f"{n} cities, {a.perms} numberings at once, {limit} s each; record in {out / 'record'}")
    System(system).run(DiskStore(out / "record"), log=lambda *x: None)
    C = list(read(DiskStore(out / "record")))
    of = lambda ab: [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == ab]
    for ans in of("solve"):
        pv = ans["provenance"]
        print(f"back end {pv.get('backend')}, {pv.get('gpu')}, {pv.get('seconds')} s on the clock")
    for c in of("check"):
        for perm, ok, length, reason in c["tours"]:
            print(f"  numbering {perm}: {length if ok else 'refused: ' + reason}")
    best = of("best")
    print("admitted:", f"length {best[0]['length']} (numbering {best[0]['perm']})" if best else "no feasible tour")
    text = "".join(f.read_bytes().decode("latin1") for f in (out / "record").rglob("*") if f.is_file())
    assert not any(os.environ[name] in text for name in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET")), "a credential is in the record"
    for name in ("MODAL_TOKEN_ID", "MODAL_TOKEN_SECRET"):
        os.environ.pop(name)
    problems = verify(C)
    print(f"replay (R2) of {len(C)} events without the GPU:", problems or "OK")
    (out / "DONE.txt").write_text(f"{len(C)} events, replay {'OK' if not problems else problems}\n", encoding="utf8")


if __name__ == "__main__":
    main()
