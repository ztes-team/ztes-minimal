"""Run one arm of llm-assist with a language model, continuing the record if it exists.

    python examples/llm-assist/live.py ZS --keys llm.env --out runs/zs-1 [--provider openai]
                                         [--model gpt-5.5] [--effort medium]

Arms: Z (ZTES alone), ZS (ZTES, the model on segments where it is stuck), ZR (ZTES, the model puts
back cities taken out of the best tour where it is stuck), ZW (ZTES, the model on the whole instance
where it is stuck), L (the model alone). The system is copied once into --out with
its arm set, and the record is kept in --out/record. If the process is stopped, the same command
continues the record: answers already recorded are read from it, never asked again.

The key of the provider is placed in the environment of this process only; it is never printed and
never recorded. At the end the script prints every call with its verdict, the best tours, and the
tokens spent until the best came within 1 % of the reference and until it reached it. The reference
(HiGHS, in system.json) is read here only, never by a specification.
"""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

PROVIDERS = {
    "openai":     ("https://api.openai.com/v1", "gpt-5.5", "OPENAI_API_KEY"),
    "groq":       ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "nvidia/nemotron-3.5-lightning:free", "OPENROUTER_API_KEY"),
}


def keys(path):
    out = {}
    for line in Path(path).read_text(encoding="utf8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip()
    return out


def report(C, ref):
    of = lambda a: [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a]
    asks, checks, bests = of("ask"), {c["call"]: c for c in of("check")}, []
    spent, tokens_at = 0, {}
    print(f"\n{'call':>4} {'kind':8} {'tokens':>7}  verdict")
    for e in C:                                   # in the order of the record
        c = e["coord"]
        if c.get("kind") != "exec":
            continue
        p = e["payload"]
        if c["abstraction"] == "ask":
            spent += p["provenance"].get("tokens", 0)
        if c["abstraction"] == "best":
            bests.append((p["length"], p["from"], spent))
            for target, name in ((ref * 101 // 100, "1%"), (ref, "opt")):
                if p["length"] <= target and name not in tokens_at:
                    tokens_at[name] = spent
    for w in asks:
        v = checks.get(w["call"], {})
        kind = w["input"]["task"]["kind"]
        verdict = ("improves: " + str(v["length"]) if v.get("improved") else
                   "feasible, not shorter: " + str(v["length"]) if v.get("feasible") else
                   "refused: " + v.get("reason", "(no verdict yet)")) if v else "(no verdict yet)"
        print(f"{w['call']:>4} {kind:8} {w['provenance'].get('tokens', 0):>7}  {verdict[:110]}")
    print("best:", " -> ".join(f"{L} ({f})" for L, f, _ in bests))
    final = bests[-1][0] if bests else None
    print(f"reference {ref}; final {final}" + (f", gap {100 * (final - ref) / ref:.2f} %" if final else ""))
    print(f"local-search moves admitted: {len(of('improve'))}; calls: {len(asks)}; tokens: {spent}")
    print(f"tokens until within 1 %: {tokens_at.get('1%', '—')}; until the reference: {tokens_at.get('opt', '—')}")
    return {"final": final, "tokens": spent, "calls": len(asks), "moves": len(of("improve")),
            "tokens_to_1pct": tokens_at.get("1%"), "tokens_to_opt": tokens_at.get("opt")}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=["Z", "ZS", "ZW", "ZR", "L"])
    p.add_argument("--keys", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--provider", default="openai", choices=sorted(PROVIDERS))
    p.add_argument("--model")
    p.add_argument("--effort", default="low")
    p.add_argument("--instance", help="a JSON file with D, A, B, PAIRS and reference: this instance instead of the one in system.json")
    p.add_argument("--deadline", type=float, default=0, help="seconds after which no new call is started (0: none);"
                   " the run stops cleanly and the same command continues it")
    a = p.parse_args()

    from ztes.substrate.replay import verify
    from ztes.substrate.store import DiskStore, read
    from ztes.system.system import System

    out = Path(a.out)
    system_dir = out / "system"
    if not system_dir.exists():
        shutil.copytree(HERE, system_dir, ignore=shutil.ignore_patterns("live.py", "__pycache__", "runs"))
        s = json.loads((system_dir / "system.json").read_text(encoding="utf8"))
        s["constants"]["ARM"] = a.arm
        if a.instance:
            inst = json.loads(Path(a.instance).read_text(encoding="utf8"))
            for k in ("D", "A", "B", "PAIRS"):
                s["constants"][k] = inst[k]
            s["constants"]["OPT"] = inst["reference"]["length"]
            s["reference"] = {"length": inst["reference"]["length"], "walk": inst["reference"]["walk"],
                              "by": "HiGHS, proved optimal; not read by any specification"}
            s["generator"] = inst.get("gen", {})
            s.pop("expect", None)
        (system_dir / "system.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    s = json.loads((system_dir / "system.json").read_text(encoding="utf8"))
    ref = s["reference"]["length"]

    base, model, keyname = PROVIDERS[a.provider]
    k = keys(a.keys).get(keyname)
    if not k:
        sys.exit(f"{keyname} is not in {a.keys}")
    os.environ.update(LLM_BASE_URL=base, LLM_MODEL=a.model or model, LLM_API_KEY=k, LLM_REASONING_EFFORT=a.effort)
    run_note = out / "run.json"
    if not run_note.exists():
        run_note.write_text(json.dumps({"arm": a.arm, "provider": a.provider, "model": a.model or model,
                                        "effort": a.effort}, indent=2) + "\n")

    import time
    from ztes.external import llm
    began, plain = time.monotonic(), llm.Adapter.invoke

    class Deadline(Exception):
        pass

    def bounded(self, x):                                # no new call after the deadline: stop, continue later
        if a.deadline and time.monotonic() - began > a.deadline:
            raise Deadline()
        return plain(self, x)
    llm.Adapter.invoke = bounded

    store = DiskStore(out / "record")
    print(f"arm {a.arm}, {a.provider} {a.model or model}, effort {a.effort}; record {out / 'record'}"
          f" ({len(read(store))} events before this run)", flush=True)
    try:
        System(system_dir).run(store, log=lambda *x: None)
    except Deadline:
        print(f"deadline: stopped with {len(read(store))} events; run the same command again to continue")
        return
    C = list(read(store))
    for f in (out / "record").iterdir():
        if f.is_file():
            assert k not in f.read_bytes().decode("latin1"), "the key is in the record"
    result = report(C, ref)
    os.environ["LLM_BASE_URL"] = "http://127.0.0.1:9/v1"
    os.environ.pop("LLM_API_KEY")
    problems = verify(C)
    print("replay (R2) without the service:", problems or "OK")
    result.update(arm=a.arm, model=a.model or model, effort=a.effort, events=len(C), replay=not problems,
                  reference=ref, n=len(s["constants"]["D"]))
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    with open(out / "record.jsonl", "w", encoding="utf8") as f:
        for e in C:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
