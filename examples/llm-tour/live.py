"""Run llm-tour with a real language model, then show what the record holds and what replay does.

    python examples/llm-tour/live.py groq       --keys C:\\oee\\keys\\llm.env --out runs/groq-1
    python examples/llm-tour/live.py openrouter --keys C:\\oee\\keys\\llm.env --out runs/or-1
    python examples/llm-tour/live.py openai     --keys C:\\oee\\keys\\llm.env --out runs/openai-1

A keys file has lines NAME=VALUE (GROQ_API_KEY=…, OPENROUTER_API_KEY=…, OPENAI_API_KEY=…). The key of the chosen
provider is put in the environment of this process only; it is never printed, and it is never part
of the record (the adapter llm sends it in a header and records only the model that answered).

What the script does:
  1. runs the system with the provider (one record, in --out);
  2. prints every call: the walk the model wrote, the verdict and its reason, the best so far;
  3. replays the record (R2) with the network switched off for the adapter: the service is not called;
  4. runs the system again with ZTES_FROM_RECORD=--out and no endpoint: the answers are read from
     the payloads of the first record, and the new record is the same.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

PROVIDERS = {
    "groq":       ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b", "GROQ_API_KEY"),   # reasoning_effort low
    "openrouter": ("https://openrouter.ai/api/v1", "nvidia/nemotron-3.5-lightning:free", "OPENROUTER_API_KEY"),
    "openai":     ("https://api.openai.com/v1", "gpt-5.5", "OPENAI_API_KEY"),
    "stand-in":   ("http://127.0.0.1:8765/v1", "stand-in", "STAND_IN_KEY"),   # stand_in.py, for a dry run
}


def keys(path):
    """NAME=VALUE lines of a keys file (blank lines and # comments skipped)."""
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def of(C, a):
    return [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a]


last_error = [""]


def table(C):
    asked, checks, bests = of(C, "ask"), {c["call"]: c for c in of(C, "check")}, of(C, "best")
    print(f"\n{'call':>4}  {'model':24}  {'walk':26} {'verdict':10} reason")
    for w in asked:
        c = checks.get(w["call"], {})
        verdict = (f"{c['length']}" if c.get("feasible") else "infeasible") if c else "(none)"
        print(f"{w['call']:>4}  {w['provenance'].get('model', '')[:24]:24}  {str(c.get('walk', ''))[:26]:26} "
              f"{verdict:10} {c.get('reason', '')}")
    print("best:", " -> ".join(f"{b['length']} (call {b['call']})" for b in bests) or "none")
    if not asked:
        print("no answer was admitted; the service said:", last_error[0] or "(nothing)")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("provider", choices=sorted(PROVIDERS))
    p.add_argument("--keys", required=True)
    p.add_argument("--out", required=True, help="directory of the record (must not exist)")
    p.add_argument("--model", help="another model of the provider")
    a = p.parse_args()

    from ztes.substrate.replay import verify
    from ztes.substrate.store import DiskStore, MemoryStore, read
    from ztes.system.system import System

    base, model, keyname = PROVIDERS[a.provider]
    k = keys(a.keys).get(keyname)
    if not k:
        sys.exit(f"{keyname} is not in {a.keys}")
    out = Path(a.out)
    if out.exists():
        sys.exit(f"{out} exists: choose a new directory for a new record")
    os.environ.update(LLM_BASE_URL=base, LLM_MODEL=a.model or model, LLM_API_KEY=k)
    effort = {"groq": "low", "openrouter": "none", "openai": "low"}.get(a.provider)   # so that reasoning leaves tokens for the answer
    if effort:
        os.environ.setdefault("LLM_REASONING_EFFORT", effort)
    from ztes.external import llm
    probe = llm.Adapter.invoke
    def watched(self, x):                                # keeps the last error, to say why nothing was admitted
        r = probe(self, x)
        last_error[0] = r[3] or last_error[0]
        return r
    llm.Adapter.invoke = watched

    example = ROOT / "examples" / "llm-tour"
    print(f"1. run with {a.provider} ({a.model or model}); record in {out}")
    System(example).run(DiskStore(out), log=lambda *x: None)
    C = list(read(DiskStore(out)))
    table(C)
    assert all(k not in f.read_bytes().decode("latin1") for f in out.iterdir() if f.is_file()), "the key is in the record"

    for v in ("LLM_BASE_URL", "LLM_API_KEY"):
        os.environ.pop(v)
    os.environ["LLM_BASE_URL"] = "http://127.0.0.1:9/v1"           # nothing listens there
    print(f"\n2. replay (R2) of {len(C)} events without the service:", verify(C) or "OK")

    os.environ["ZTES_FROM_RECORD"] = str(out)
    again = MemoryStore()
    System(example).run(again, log=lambda *x: None)
    same = list(read(again)) == C
    print(f"3. run again from the record, without the service: {'the same record' if same else 'a different record'}")


if __name__ == "__main__":
    main()
