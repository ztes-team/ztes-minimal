"""Generate the system examples/lineage/chain (G = 10 generations). Run from examples/lineage.

Generation h records a boundary observation o_h, a result rho_h judged by the rule in force (version h
of the criterion and the ontology of `result`), an anticipation a_h that names the threshold of the
next rule, and a governing event gamma_{h+1} of `steward`, which reads a_h and carries version h + 1
of the rule. The DESIGN.md of chain and the "expect" of its system.json are kept when it is generated again.
"""
import json
import os

G = 10
SCHED = [5, 3, 7, 4, 6, 2, 8, 5, 3, 6, 4]          # threshold T of the rule of generation h = SCHED[h - 1]
ROOT = "chain"


def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def js(x):
    return json.dumps(x, indent=2, ensure_ascii=False) + "\n"


A = f"{ROOT}/abstractions"

# ---- observe: the boundary; one draw below 10 per generation, once the rule of the generation is in force
w(f"{A}/observe/ontology.v1.json", js({
    "note": "[ω] boundary: one observation, a draw below 10",
    "boundary": True, "returns": "Obs", "inputs": {"context": {}}}))
w(f"{A}/observe/criterion.v1.json", js({
    "note": "[τ] one observation per generation, after the steward has installed its rule; at most G",
    "inputs": {"context": ["obs_n", "stw_n"], "candidate": {"name": "w", "type": "Obs"}}}))
w(f"{A}/observe/criterion.v1.py",
  "def tau(G, obs_n, stw_n, w):\n"
  "    # [τ] one observation per generation, once the rule of the generation is in force; at most G\n"
  "    return obs_n == stw_n and obs_n < G and len(w) == 1 and 0 <= w[0] < 10\n")

# ---- result: the rule of the generation; version h has the threshold SCHED[h - 1]
ctx_r = ["obs_last", "obs_n", "res_n"]
w(f"{A}/result/ontology.v1.json", js({
    "note": "[ω] the result of the generation under the rule in force: does the observation reach T",
    "inputs": {"context": ctx_r}, "returns": "Result", "constants": {"T": SCHED[0]}}))
w(f"{A}/result/ontology.v1.py",
  "def omega(T, obs_last, obs_n, res_n):\n"
  "    # [ω] one result per observation: whether it reaches the threshold T of the rule in force\n"
  "    if res_n < obs_n:\n"
  "        return {\"h\": obs_n, \"o\": obs_last[0], \"pass\": obs_last[0] >= T}\n"
  "    return None\n")
w(f"{A}/result/criterion.v1.json", js({
    "note": "[τ] the rule in force: one result per observation, judged against its threshold T",
    "inputs": {"context": ctx_r, "candidate": {"name": "w", "type": "Result"}}, "constants": {"T": SCHED[0]}}))
w(f"{A}/result/criterion.v1.py",
  "def tau(T, obs_last, obs_n, res_n, w):\n"
  "    # [τ] the rule in force: one result per observation, and its verdict against the threshold T\n"
  "    return (res_n < obs_n and w[\"h\"] == obs_n and w[\"o\"] == obs_last[0]\n"
  "            and w[\"pass\"] == (obs_last[0] >= T))\n")
change = []
for k in range(2, G + 2):
    T = SCHED[k - 1]
    w(f"{A}/result/criterion.v{k}.json", js({
        "note": f"[τ] the rule of generation {k}: threshold {T}; carried by the steward",
        "inputs": {"context": ctx_r, "candidate": {"name": "w", "type": "Result"}},
        "constants": {"T": T}, "body_file": "criterion.v1.py"}))
    w(f"{A}/result/ontology.v{k}.json", js({
        "note": f"[ω] the result under the rule of generation {k}: threshold {T}; carried by the steward",
        "inputs": {"context": ctx_r}, "returns": "Result", "constants": {"T": T}, "body_file": "ontology.v1.py"}))
    change += [f"result/criterion.v{k}", f"result/ontology.v{k}"]

# ---- anticipate: at the end of a generation, the threshold of the next rule
ctx_a = ["res_last", "res_n", "ant_n"]
w(f"{A}/anticipate/ontology.v1.json", js({
    "note": "[ω] the anticipation of the generation: the threshold of the next rule, after its result",
    "inputs": {"context": ctx_a}, "returns": "Anticipation"}))
w(f"{A}/anticipate/ontology.v1.py",
  "def omega(SCHED, res_last, res_n, ant_n):\n"
  "    # [ω] after the result of a generation: name the threshold of the rule of the next one\n"
  "    if ant_n < res_n:\n"
  "        return {\"h\": res_n, \"next\": SCHED[res_n], \"passed\": res_last[\"pass\"]}\n"
  "    return None\n")
w(f"{A}/anticipate/criterion.v1.json", js({
    "note": "[τ] one anticipation per result, naming the scheduled threshold",
    "inputs": {"context": ctx_a, "candidate": {"name": "w", "type": "Anticipation"}}}))
w(f"{A}/anticipate/criterion.v1.py",
  "def tau(SCHED, res_last, res_n, ant_n, w):\n"
  "    # [τ] one anticipation per result: the scheduled threshold, and the verdict of the result\n"
  "    return (ant_n < res_n and w[\"h\"] == res_n and w[\"next\"] == SCHED[res_n]\n"
  "            and w[\"passed\"] == res_last[\"pass\"])\n")

# ---- steward: the governing event of each generation; carries the next version of the rule
ctx_s = ["ant_last", "ant_n", "stw_n"]
w(f"{A}/steward/ontology.v1.json", js({
    "note": "[ω] after an anticipation: carry the next version of the rule (criterion and ontology of result)",
    "inputs": {"context": ctx_s}, "returns": "Change"}))
w(f"{A}/steward/ontology.v1.py",
  "def omega(G, CHANGE, ant_last, ant_n, stw_n):\n"
  "    # [ω] one governing event per anticipation: the next version of the rule, carried (R1)\n"
  "    if stw_n < ant_n and stw_n < G:\n"
  "        return {\"h\": ant_n, \"specifications\": CHANGE[2 * stw_n:2 * stw_n + 2]}\n"
  "    return None\n")
w(f"{A}/steward/criterion.v1.json", js({
    "note": "[τ] the authority in force: the next rule of result, with the anticipated threshold",
    "inputs": {"context": ctx_s, "candidate": {"name": "w", "type": "Change"}}}))
w(f"{A}/steward/criterion.v1.py",
  "def tau(G, ant_last, ant_n, stw_n, w):\n"
  "    # [τ] the authority in force: once per anticipation, the criterion and the ontology of result,\n"
  "    #     both with the threshold the anticipation names\n"
  "    s = w[\"specifications\"]\n"
  "    return (stw_n < ant_n and stw_n < G and w[\"h\"] == ant_n and len(s) == 2\n"
  "            and [x.get(\"abstraction\") for x in s] == [\"result\", \"result\"]\n"
  "            and [x.get(\"role\") for x in s] == [\"criterion\", \"ontology\"]\n"
  "            and all(x.get(\"constants\", {}).get(\"T\") == ant_last[\"next\"] for x in s))\n")

system = {
    "system": "lineage-chain",
    "title": "A lineage of ten generations: each records an observation, a result under the rule in force, "
             "an anticipation, and a governing event that carries the next rule",
    "abstractions": ["observe", "result", "anticipate", "steward"],
    "types": {
        "Obs": {"list": "integer"},
        "Result": {"record": {"h": "integer", "o": "integer", "pass": "boolean"}},
        "Anticipation": {"record": {"h": "integer", "next": "integer", "passed": "boolean"}},
        "Change": {"record": {"h": "integer", "specifications": {"list": "specification"}}},
    },
    "constants": {"G": G, "SCHED": SCHED, "CHANGE": {"$specifications": change}},
    "sources": {"observe": {"random": {"seed": 301, "size": 1, "below": 10}}},
    "bindings": {
        "obs_n": {"from": "observe", "select": "count"},
        "obs_last": {"from": "observe", "select": "last", "type": "Obs", "default": [0],
                     "note": "the latest observation; [0] before any"},
        "res_n": {"from": "result", "select": "count"},
        "res_last": {"from": "result", "select": "last", "type": "Result",
                     "default": {"h": 0, "o": 0, "pass": False}, "note": "the latest result"},
        "ant_n": {"from": "anticipate", "select": "count"},
        "ant_last": {"from": "anticipate", "select": "last", "type": "Anticipation",
                     "default": {"h": 0, "next": 0, "passed": False}, "note": "the latest anticipation"},
        "stw_n": {"from": "steward", "select": "count"},
    },
    "plan": [{"phase": 1}, {"phase": 2}, {"phase": 3}],
    "expect": (json.load(open(f"{ROOT}/system.json", encoding="utf-8"))["expect"]
               if os.path.exists(f"{ROOT}/system.json") else {"events": 9 + 4 * G}),
}
w(f"{ROOT}/system.json", js(system))
print("written", ROOT)
