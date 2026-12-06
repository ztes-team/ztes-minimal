"""Run one arm of llm-organize with a language model, continuing the record if it exists.

    python examples/llm-organize/live.py FD --keys llm.env --out runs/fd-1 --instance instances/n30-s6.json
                                           [--provider openai] [--model gpt-6.2-astra]

Arms: Z (ZTES alone), F (one deep look at the instance, then ZTES), D (ZTES, a diagnosis at every
stall), FD (both); Fm (F with medium reasoning), D3 (D with STALL 3), FD3 (FD with STALL 3 and R 12);
D6n (D without reasoning, STALL 6, at most 30 calls); D6v (D6n asking for K = 6 different sets in one
answer, with a probability each, STALL 4); D6vm (D6v, each diagnosis also told where to look first, a
different principle after each repair: MODES). The system is copied once into --out with its arm set, and the record is kept in
--out/record. If the process is stopped, the same command continues the record: answers already
recorded are read from it, never asked again.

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
    "openai":     ("https://api.openai.com/v1", "gpt-6.2-astra", "OPENAI_API_KEY"),
    "deepseek":   ("https://api.deepseek.com", "deepseek-v4-pro", "DEEPSEEK_API_KEY"),
    "groq":       ("https://api.groq.com/openai/v1", "openai/gpt-oss-120b", "GROQ_API_KEY"),
    "openrouter": ("https://openrouter.ai/api/v1", "nvidia/nemotron-3.5-lightning:free", "OPENROUTER_API_KEY"),
    "random":     (None, "random-sets", None),        # the control: random_sets.py, no model, no key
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
    def exe(a):
        return [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a]
    calls = [(a, p) for a in ("frame", "diagnose") for p in exe(a)]
    tok = {k: sum(p["provenance"].get(k, 0) for _, p in calls)
           for k in ("tokens", "prompt_tokens", "cached_tokens", "completion_tokens", "reasoning_tokens")}
    spent, at, bests = 0, {}, []
    for e in C:
        c = e["coord"]
        if c.get("kind") != "exec":
            continue
        p = e["payload"]
        if c["abstraction"] in ("frame", "diagnose"):
            spent += p["provenance"].get("tokens", 0)
        if c["abstraction"] == "best":
            bests.append((p["length"], p["from"]))
            for target, name in ((ref * 101 // 100, "1%"), (ref, "opt")):
                if p["length"] <= target and name not in at:
                    at[name] = spent
    for f in exe("framed"):
        print(f"frame: valid {f['valid']}  {f['reason']}")
    for r in exe("repair"):
        print(f"repair {r['call']}: out {r['out']} -> {r['length']} {'improves' if r['improved'] else ''} {r['reason']}"
              f" (sets {len(r.get('sets', []))}, known {r.get('known', 0)})")
    print("stalls:", [s["length"] for s in exe("stall")])
    print("best:", " -> ".join(f"{L} ({f})" for L, f in bests))
    final = bests[-1][0] if bests else None
    print(f"reference {ref}; final {final}" + (f", gap {100 * (final - ref) / ref:.2f} %" if final else ""))
    print(f"calls {len(calls)}; tokens {tok}; local moves {len(exe('improve'))}")
    print(f"tokens until within 1 %: {at.get('1%', '—')}; until the reference: {at.get('opt', '—')}")
    return {"final": final, "calls": len(calls), "moves": len(exe("improve")), "stalls": len(exe("stall")),
            "tokens_to_1pct": at.get("1%"), "tokens_to_opt": at.get("opt"), **tok,
            "frame_tokens": sum(p["provenance"].get("tokens", 0) for a, p in calls if a == "frame"),
            "diagnose_tokens": sum(p["provenance"].get("tokens", 0) for a, p in calls if a == "diagnose")}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=["Z", "F", "D", "FD", "Fm", "D3", "FD3", "D6n", "D6v", "D6vm"])
    p.add_argument("--keys", required=True)
    p.add_argument("--out", required=True)
    p.add_argument("--provider", default="openai", choices=sorted(PROVIDERS))
    p.add_argument("--model")
    p.add_argument("--effort", default="low", help="unused: the efforts are constants of the system (FRAME_EFFORT, DIAG_EFFORT)")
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
        shutil.copytree(HERE, system_dir, ignore=shutil.ignore_patterns("live.py", "random_sets.py", "__pycache__", "runs"))
        s = json.loads((system_dir / "system.json").read_text(encoding="utf8"))
        s["constants"]["FRAME"] = a.arm in ("F", "FD", "Fm", "FD3")
        s["constants"]["DIAGNOSE"] = a.arm in ("D", "FD", "D3", "FD3", "D6n", "D6v", "D6vm")
        if a.arm in ("D6n", "D6v", "D6vm"):               # many quick diagnoses, without reasoning
            s["constants"]["DIAG_EFFORT"] = "none"
            s["constants"]["STALL"] = 6
            s["constants"]["CALLS"] = 30
        if a.arm in ("D6v", "D6vm"):                      # several sets per answer, as a distribution
            s["constants"]["K"] = 6
            s["constants"]["STALL"] = 4
            s["constants"]["SYSTEM"] = s["constants"]["SYSTEM"].replace(
                "End every answer with one JSON list of city numbers, and write nothing after it.",
                "End every answer with the JSON lists the task asks for, and write nothing after them.")
            s["constants"]["DIAGNOSE_TASK"] = s["constants"]["DIAGNOSE_TASK"].replace(
                "Give the cities as a JSON list.",
                "Give {K} such sets, each from a different idea of what is wrong, as a distribution: one line per set,"
                " the probability that taking it out leads to a shorter tour, then the set as a JSON list."
                " Draw the sets from the whole distribution, not only the most likely ones.")
        if a.arm == "D6vm":                               # a different principle after each repair
            s["constants"]["MODES"] = [
                "the legs of the tour that are long compared with the distances from their cities to other cities.",
                "the cities that wait long for their windows to open.",
                "the cities whose start is close to their latest start, so that they leave no slack.",
                "the cities tied by the precedence pairs.",
                "one stretch of consecutive cities in the first half of the tour.",
                "one stretch of consecutive cities in the second half of the tour."]
        if a.arm == "Fm":                                 # the deep look with medium reasoning
            s["constants"]["FRAME_EFFORT"] = "medium"
        if a.arm in ("D3", "FD3"):                        # more patience at a stall
            s["constants"]["STALL"] = 3
        if a.arm == "FD3":                                # and a larger set of cities per diagnosis
            s["constants"]["R"] = 12
        if a.instance:
            inst = json.loads(Path(a.instance).read_text(encoding="utf8"))
            for k in ("D", "A", "B", "PAIRS"):
                s["constants"][k] = inst[k]
            s["constants"]["KEY"] = "llm-organize:" + Path(a.instance).stem
            s["reference"] = {"length": inst["reference"]["length"], "walk": inst["reference"]["walk"],
                              "by": "HiGHS, proved optimal; not read by any specification"}
            s["generator"] = inst.get("gen", {})
            s.pop("expect", None)
        (system_dir / "system.json").write_text(json.dumps(s, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    s = json.loads((system_dir / "system.json").read_text(encoding="utf8"))
    ref = s["reference"]["length"]

    base, model, keyname = PROVIDERS[a.provider]
    if a.provider == "random":                           # the control endpoint, in this process
        from random_sets import RandomSets
        base, k = RandomSets(seed=out.name).url, "none"   # the name of the run seeds the draw
    else:
        k = keys(a.keys).get(keyname)
        if not k:
            sys.exit(f"{keyname} is not in {a.keys}")
    os.environ.update(LLM_BASE_URL=base, LLM_MODEL=a.model or model, LLM_API_KEY=k)
    run_note = out / "run.json"
    if not run_note.exists():
        run_note.write_text(json.dumps({"arm": a.arm, "provider": a.provider, "model": a.model or model,
                                        "frame_effort": s["constants"]["FRAME_EFFORT"],
                                        "diagnose_effort": s["constants"]["DIAG_EFFORT"]}, indent=2) + "\n")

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
        if f.is_file() and a.provider != "random":
            assert k not in f.read_bytes().decode("latin1"), "the key is in the record"
    result = report(C, ref)
    os.environ["LLM_BASE_URL"] = "http://127.0.0.1:9/v1"
    os.environ.pop("LLM_API_KEY")
    problems = verify(C)
    print("replay (R2) without the service:", problems or "OK")
    result.update(arm=a.arm, model=a.model or model, events=len(C), replay=not problems,
                  reference=ref, n=len(s["constants"]["D"]))
    (out / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    with open(out / "record.jsonl", "w", encoding="utf8") as f:
        for e in C:
            f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
