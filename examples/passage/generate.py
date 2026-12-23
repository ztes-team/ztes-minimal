"""Generate the three passage systems: direct, snapshot, rhythm (n = 4 members). Run from examples/passage."""
import json, os
N, K, P, BELOW = 4, 12, 7, 10
members = [f"m{j}" for j in range(1, N + 1)]
def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write(text)
def js(x): return json.dumps(x, indent=2, ensure_ascii=False) + "\n"

common_types = {"Report": {"list": "integer"}}
consts = {"N": N, "K": K, "P": P}

def member_files(root):
    for j, m in enumerate(members, 1):
        a = f"{root}/abstractions/{m}"
        w(f"{a}/ontology.v1.json", js({"note": "[ω] boundary: one presence report, a draw below 10; present when it is below P",
                                       "boundary": True, "returns": "Report", "inputs": {"context": {}}}))
        w(f"{a}/criterion.v1.json", js({"note": "[τ] at most K reports, each one draw below 10",
                                        "inputs": {"context": {"k": "self_count"}, "candidate": {"name": "w", "type": "Report"}}}))
        w(f"{a}/criterion.v1.py", "def tau(K, k, w):\n    # [τ] at most K reports, each one draw below 10\n    return k < K and len(w) == 1 and 0 <= w[0] < 10\n")

MEMBERS = {"m1": [[1], [1], [2], [5], [9], [3], [9], [7], [0], [0], [3], [7]], "m2": [[0], [4], [1], [7], [5], [1], [5], [9], [4], [1], [0], [6]], "m3": [[8], [9], [0], [9], [6], [8], [9], [4], [8], [4], [3], [5]], "m4": [[6], [9], [0], [2], [4], [2], [6], [8], [7], [7], [5], [8]]}
EXPECT = {"direct": {"events": 60, "values": {"passage": [{"round": 0, "at": [11, 11, 11, 11]}]},
                     "any_schedule": {"note": "the reports of every member are the same under every schedule; the passage depends on the serialization", "values": MEMBERS}},
          "snapshot": {"events": 74, "values": {"passage": [{"round": 3, "at": []}]},
                       "any_schedule": {"note": "the reports of every member are the same under every schedule; the merge reads their interleaving, and the passage follows the merge", "values": MEMBERS}},
          "rhythm": {"events": 74, "values": {"passage": [{"round": 3, "at": []}]}}}


def system(root, name, title, abstractions, bindings, expect_note):
    d = {"system": name, "title": title, "abstractions": abstractions,
         "types": {**common_types,
                   "Round": {"record": {"r": "integer", "present": {"list": "integer"}, "seen": "integer"}},
                   "Passage": {"record": {"round": "integer", "at": {"list": "integer"}}}},
         "constants": consts,
         "sources": {m: {"random": {"seed": 100 + j, "size": 1, "below": BELOW}} for j, m in enumerate(members, 1)},
         "bindings": {"self_count": {"from": "$self", "select": "count"}, "k": {"from": "$self", "select": "count", "note": "how many events this abstraction has recorded"}, **bindings},
         "plan": [{"phase": 1}, {"phase": 2}, {"phase": 3}],
         "expect": EXPECT[root]}
    w(f"{root}/system.json", js(d))

last = {f"l{j}": {"from": m, "select": "last", "type": "Report", "default": [9], "note": f"the latest report of {m}; absent before any"} for j, m in enumerate(members, 1)}
cnt = {f"c{j}": {"from": m, "select": "count"} for j, m in enumerate(members, 1)}
alls = {f"a{j}": {"from": m, "select": "all", "type": "Report"} for j, m in enumerate(members, 1)}
L = ", ".join(f"l{j}" for j in range(1, N + 1)); Cn = ", ".join(f"c{j}" for j in range(1, N + 1)); A = ", ".join(f"a{j}" for j in range(1, N + 1))

# ---- direct: the passage reads the presence streams itself (no merge; outside Principle R)
r = "direct"
member_files(r)
system(r, "passage-direct", "Synchronized passage read directly from the presence streams (outside Principle R)",
       members + ["passage"], {**last, **cnt}, "")
ctx = list(last) + list(cnt) + ["k"]
w(f"{r}/abstractions/passage/ontology.v1.json", js({"note": "[ω] pass when the latest report of every member is present", "inputs": {"context": ctx}, "returns": "Passage"}))
w(f"{r}/abstractions/passage/ontology.v1.py", f"def omega(P, {L}, {Cn}, k):\n    # [ω] pass once, when the latest report of every member is present; 'at' names those reports\n    if k == 0 and all(x[0] < P for x in [{L}]):\n        return {{\"round\": 0, \"at\": [{Cn}]}}\n    return None\n")
w(f"{r}/abstractions/passage/criterion.v1.json", js({"note": "[τ] the latest report of every member is present", "inputs": {"context": ctx, "candidate": {"name": "w", "type": "Passage"}}}))
w(f"{r}/abstractions/passage/criterion.v1.py", f"def tau(P, {L}, {Cn}, k, w):\n    # [τ] once, and every latest report is present\n    return k == 0 and all(x[0] < P for x in [{L}]) and w == {{\"round\": 0, \"at\": [{Cn}]}}\n")

# ---- snapshot: a merge records who is present whenever a report arrives; the passage reads the merge
def passage_on_merge(r):
    ctx = ["rounds", "k"]
    w(f"{r}/abstractions/passage/ontology.v1.json", js({"note": "[ω] pass at the first complete round the merge has recorded", "inputs": {"context": ctx}, "returns": "Passage"}))
    w(f"{r}/abstractions/passage/ontology.v1.py", "def omega(N, rounds, k):\n    # [ω] pass once, at the first complete round recorded by the merge\n    full = [x for x in rounds if len(x[\"present\"]) == N]\n    return {\"round\": full[0][\"r\"], \"at\": []} if k == 0 and full else None\n")
    w(f"{r}/abstractions/passage/criterion.v1.json", js({"note": "[τ] the round named is the first complete one", "inputs": {"context": ctx, "candidate": {"name": "w", "type": "Passage"}}}))
    w(f"{r}/abstractions/passage/criterion.v1.py", "def tau(N, rounds, k, w):\n    # [τ] once, at the first complete round recorded by the merge\n    full = [x for x in rounds if len(x[\"present\"]) == N]\n    return k == 0 and len(full) > 0 and w == {\"round\": full[0][\"r\"], \"at\": []}\n")

r = "snapshot"
member_files(r)
system(r, "passage-snapshot", "Synchronized passage over a merge that records who is present when it is invoked",
       members + ["merge", "passage"],
       {**last, "total": {"from": members, "select": "count", "note": "reports of all members so far"},
        "prev": {"from": "merge", "select": "last", "type": "Round", "default": {"r": 0, "present": [], "seen": 0}},
        "rounds": {"from": "merge", "select": "all", "type": "Round"}}, "")
ctx = list(last) + ["total", "prev", "k"]
body = f"    xs = [{L}]\n    present = [j + 1 for j in range(len(xs)) if xs[j][0] < P]\n    return {{\"r\": k + 1, \"present\": present, \"seen\": total}} if total > prev[\"seen\"] else None\n"
w(f"{r}/abstractions/merge/ontology.v1.json", js({"note": "[ω] a round: who is present now, by the latest reports; only after a new report", "inputs": {"context": ctx}, "returns": "Round"}))
w(f"{r}/abstractions/merge/ontology.v1.py", f"def omega(P, {L}, total, prev, k):\n    # [ω] the members whose latest report is present, recorded after a new report (Principle R)\n{body}")
w(f"{r}/abstractions/merge/criterion.v1.json", js({"note": "[τ] the round records the latest reports", "inputs": {"context": ctx, "candidate": {"name": "w", "type": "Round"}}}))
w(f"{r}/abstractions/merge/criterion.v1.py", f"def tau(P, {L}, total, prev, k, w):\n    # [τ] the round lists exactly the members whose latest report is present\n    xs = [{L}]\n    present = [j + 1 for j in range(len(xs)) if xs[j][0] < P]\n    return total > prev[\"seen\"] and w == {{\"r\": k + 1, \"present\": present, \"seen\": total}}\n")
passage_on_merge(r)

# ---- rhythm: round r pairs the r-th report of every member
r = "rhythm"
member_files(r)
system(r, "passage-rhythm", "Synchronized passage over a merge with a common rhythm: round r pairs the r-th report of every member",
       members + ["merge", "passage"],
       {**alls, "rounds": {"from": "merge", "select": "all", "type": "Round"}}, "")
ctx = list(alls) + ["k"]
w(f"{r}/abstractions/merge/ontology.v1.json", js({"note": "[ω] round k + 1: the members whose (k + 1)-th report is present", "inputs": {"context": ctx}, "returns": "Round"}))
w(f"{r}/abstractions/merge/ontology.v1.py", f"def omega(P, {A}, k):\n    # [ω] round k + 1, once every member has made k + 1 reports\n    xs = [{A}]\n    if all(len(a) > k for a in xs):\n        return {{\"r\": k + 1, \"present\": [j + 1 for j in range(len(xs)) if xs[j][k][0] < P], \"seen\": k + 1}}\n    return None\n")
w(f"{r}/abstractions/merge/criterion.v1.json", js({"note": "[τ] the round pairs the (k + 1)-th reports", "inputs": {"context": ctx, "candidate": {"name": "w", "type": "Round"}}}))
w(f"{r}/abstractions/merge/criterion.v1.py", f"def tau(P, {A}, k, w):\n    # [τ] the round pairs the (k + 1)-th report of every member\n    xs = [{A}]\n    return all(len(a) > k for a in xs) and w == {{\"r\": k + 1, \"present\": [j + 1 for j in range(len(xs)) if xs[j][k][0] < P], \"seen\": k + 1}}\n")
passage_on_merge(r)
