"""Time the two execution modes of docs/distribution.md, `central` (one agenda) and `workers`
(one worker thread per abstraction, each with its own Z0), on the examples without external
services. Each mode runs every example once to warm up and then `--repeat` times (default 30) on a
fresh in-memory record; the medians and ranges are printed in milliseconds and, with `--out`, every
measurement is written as JSON. The times are wall-clock times of this machine and process.

    python experiments/time_modes.py --repeat 30 --out timings.json
"""
import argparse
import contextlib
import io
import json
import os
import platform
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ztes.substrate.store import MemoryStore  # noqa: E402
from ztes.system import workers  # noqa: E402
from ztes.system.system import System  # noqa: E402

SMALL = ("sqrt2", "prime-witnesses", "factorization", "dedekind-cut", "payment")
LARGER = ("agent", "aco", "aco-draw", "tsp-bnb", "tsp")


def quiet(*_, **__):
    pass


def measure(name, repeat):
    system = System(str(ROOT / "examples" / name))

    def central():
        with contextlib.redirect_stdout(io.StringIO()):
            system.run(MemoryStore(), None, log=quiet, plan=system.plan)

    def by_workers():
        with contextlib.redirect_stdout(io.StringIO()):
            workers.run(system, MemoryStore(), True, 0.002, 60.0, log=quiet, plan=system.plan)

    out = {}
    for mode, run in (("central", central), ("workers", by_workers)):
        run()
        times = []
        for _ in range(repeat):
            t0 = time.perf_counter()
            run()
            times.append((time.perf_counter() - t0) * 1000)
        out[mode] = times
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repeat", type=int, default=30)
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    result = {"repeat": args.repeat, "python": f"{platform.python_implementation()} {platform.python_version()}",
              "platform": platform.platform(), "cpus": os.cpu_count(), "examples": {}}
    for group, names in (("small", SMALL), ("larger", LARGER)):
        for name in names:
            t = measure(name, args.repeat)
            result["examples"][name] = {"group": group, **t}
            line = "   ".join(f"{m} {statistics.median(x):6.1f} ms [{min(x):.1f}-{max(x):.1f}]" for m, x in t.items())
            print(f"{group:6s} {name:16s} {line}")
    print(result["python"], result["platform"], f"{result['cpus']} CPUs")
    if args.out:
        Path(args.out).write_text(json.dumps(result, indent=1), encoding="utf8")


if __name__ == "__main__":
    main()
