"""Run many arms of llm-organize side by side, each in its own process and record, for a bounded time.

    python examples/llm-organize/batch.py jobs.json --keys llm.env --root runs --parallel 6 --deadline 110

jobs.json is a list of {"name", "arm", "instance", "provider", "model", "effort"}. A job is done when
its directory holds result.json. Every call of this script advances the jobs that are not done, for at
most --deadline seconds of new calls each, and prints where every job stands; the next call continues
from the records. Nothing is asked twice: a continued run reads the answers already recorded.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    p = argparse.ArgumentParser()
    p.add_argument("jobs")
    p.add_argument("--keys", required=True)
    p.add_argument("--root", required=True)
    p.add_argument("--parallel", type=int, default=6)
    p.add_argument("--deadline", type=float, default=110)
    p.add_argument("--max-tokens", type=int, default=0, help="no new job once the finished jobs have used this many tokens (0: no limit)")
    a = p.parse_args()
    root = Path(a.root)
    jobs = json.loads(Path(a.jobs).read_text())
    todo = [j for j in jobs if not (root / j["name"] / "result.json").exists()]
    running = []
    began = time.monotonic()
    def used():
        return sum(json.loads((root / j["name"] / "result.json").read_text()).get("tokens", 0)
                   for j in jobs if (root / j["name"] / "result.json").exists())
    for j in todo:
        if a.max_tokens and used() >= a.max_tokens:
            print(f"token limit {a.max_tokens} reached ({used()} used): no new job is started")
            break
        while len(running) >= a.parallel:
            running = [r for r in running if r.poll() is None]
            time.sleep(0.5)
        if time.monotonic() - began > a.deadline:
            break
        cmd = [sys.executable, "-u", str(HERE / "live.py"), j["arm"], "--keys", a.keys, "--out", str(root / j["name"]),
               "--provider", j.get("provider", "openai"), "--effort", j.get("effort", "low"),
               "--deadline", str(max(10.0, a.deadline - (time.monotonic() - began)))]
        if j.get("model"):
            cmd += ["--model", j["model"]]
        if j.get("instance"):
            cmd += ["--instance", os.path.expandvars(j["instance"])]   # $ZTES, $STUDY: checkouts named in the environment
        (root / j["name"]).mkdir(parents=True, exist_ok=True)
        log = open(root / j["name"] / "log.txt", "a")
        running.append(subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT))
    for r in running:
        r.wait()
    done = 0
    for j in jobs:
        res = root / j["name"] / "result.json"
        if res.exists():
            done += 1
            x = json.loads(res.read_text())
            print(f"{j['name']:26} done final {x['final']} (ref {x['reference']}) calls {x['calls']} tokens {x['tokens']}"
                  f" cached {x['cached_tokens']}/{x['prompt_tokens']} to1% {x['tokens_to_1pct']} toopt {x['tokens_to_opt']}")
        else:
            print(f"{j['name']:28} running")
    print(f"{done} of {len(jobs)} done; tokens used by finished jobs: {used()}")


if __name__ == "__main__":
    main()
