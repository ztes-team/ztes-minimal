"""External services (ztes/external, docs/external-services.md) and the example llm-tour.

The stand-in of examples/llm-tour (conftest.stand_in_llm) answers in the OpenAI-compatible chat
format, so no test needs a network or a key. What the tests show: the service is called by the
abstraction service with the input the body writes from the horizon; an answer is evidence once
admitted, and replay re-checks its input and judgment without calling the service; an error or a
refused answer leaves no event; a continued run reads earlier answers from the payloads of a
record; the same convention works over HTTP; the deterministic and stochastic adapters say which
they are.
"""
import json
import os

import pytest

from conftest import ROOT, quiet
from ztes import external
from ztes.model import validation
from ztes.substrate.replay import verify
from ztes.substrate.store import DiskStore, MemoryStore, read
from ztes.system.system import System

EXAMPLE = ROOT / "examples" / "llm-tour"


def run(store=None):
    store = store or MemoryStore()
    System(EXAMPLE).run(store, log=quiet)
    return list(read(store))


def of(C, a):
    return [e["payload"] for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a]


def test_answers_are_occurrences_and_requests_come_from_the_horizon(stand_in_llm):
    before = len(stand_in_llm.requests)
    C = run()
    asked = of(C, "ask")
    assert [w["call"] for w in asked] == [1, 2, 3, 4, 5, 6]
    assert len(stand_in_llm.requests) - before == 6                  # one call per occurrence
    users = [w["input"]["messages"][-1]["content"] for w in asked]
    assert "best feasible tour" not in users[0]
    assert all("of length 242" in u for u in users[1:5])           # the verdicts in its horizon
    assert "is infeasible: it reaches city 3 at time 196, after its window closes at 144" in users[2]
    assert "is infeasible: city 1 is visited before city 5" in users[3]
    for w in asked:
        assert w["input_sha256"] == external.digest(w["input"])
        assert w["service"] == "llm" and w["behaviour"] == "stochastic" and w["error"] == ""
        assert "not a language model" in w["provenance"]["model"]
    assert [c["length"] for c in of(C, "check")] == [242, -1, -1, -1, 175, 158]
    assert of(C, "best")[-1]["length"] == 158


def test_replay_never_calls_the_service_and_checks_the_input(stand_in_llm, monkeypatch):
    C = run()
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:9/v1")      # nothing listens there
    calls = len(stand_in_llm.requests)
    assert verify(C) == []
    assert len(stand_in_llm.requests) == calls
    forged = json.loads(json.dumps(C))
    e = next(e for e in forged if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == "ask")
    e["payload"]["input"]["messages"][-1]["content"] += " (changed)"
    assert any("external input is not the one its body gives" in why for _, why in verify(forged))


def test_without_an_endpoint_nothing_is_recorded(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL")
    C = run()
    assert of(C, "ask") == [] and of(C, "check") == []                # the error is refused by τ


def test_a_continued_run_reads_answers_from_the_record(stand_in_llm, tmp_path, monkeypatch):
    first = run(DiskStore(tmp_path / "first"))
    monkeypatch.setenv("ZTES_FROM_RECORD", str(tmp_path / "first"))
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:9/v1")      # the service is not needed
    calls = len(stand_in_llm.requests)
    again = run()
    assert len(stand_in_llm.requests) == calls
    assert of(again, "ask") == of(first, "ask") and len(again) == len(first)


def test_the_convention_over_http(stand_in_llm, monkeypatch):
    from fastapi.testclient import TestClient
    client = TestClient(external.make_app())
    assert client.get("/quantum/describe").json()["behaviour"] == "stochastic"
    x = {"function": "two_opt", "args": {"D": [[0, 1, 9], [1, 0, 1], [1, 9, 0]], "walk": [0, 2, 1]}}
    r = client.post("/emulator/invoke", json={"input": x, "input_sha256": external.digest(x), "call": 1}).json()
    assert r["behaviour"] == "deterministic" and r["output"] == {"walk": [0, 1, 2], "length": 3}
    bad = client.post("/emulator/invoke", json={"input": x, "input_sha256": "0" * 64, "call": 1})
    assert bad.status_code == 400

    import httpx
    monkeypatch.setenv("ZTES_EXTERNAL_EMULATOR", "http://external")
    monkeypatch.setattr(httpx, "post", lambda url, **kw: client.post(url.replace("http://external", ""), **kw))
    assert external.invoke("emulator", x, 1)["output"]["length"] == 3


def test_adapters_say_how_they_behave():
    q = external.ADAPTERS["quantum"]
    bell = {"qubits": 2, "gates": [{"gate": "h", "qubits": [0]}, {"gate": "cx", "qubits": [0, 1]}], "shots": 200}
    a = q.invoke(dict(bell, seed=7))
    assert a == q.invoke(dict(bell, seed=7)) and a[1] == "deterministic"
    assert {c["bits"] for c in a[0]["counts"]} <= {"00", "11"} and sum(c["count"] for c in a[0]["counts"]) == 200
    assert q.invoke(dict(bell, seed=-1))[1] == "stochastic"
    e = external.ADAPTERS["emulator"].invoke({"function": "nope"})
    assert e[1] == "deterministic" and e[3]
    assert external.invoke("nowhere", {}, 1)["error"]


def test_validation_of_an_external_ontology():
    base = {"role": "ontology", "abstraction": "a", "version": 1, "partial": True, "criterion": "a/criterion.v1",
            "boundary": True, "inputs": {"context": {}}}
    from ztes.model.ontological import OCCURRENCE
    good = dict(base, external={"service": "llm", "calls": 2}, body={"result": "{'x': 1}"}, returns=OCCURRENCE)
    assert not [p for p in validation.problems(good) if "external" in p or "body" in p or "occurrence" in p]
    assert any("needs a body" in p for p in validation.problems({k: v for k, v in good.items() if k != "body"}))
    assert any("record of an occurrence" in p for p in validation.problems(dict(good, returns="integer")))
    assert any("positive integer" in p for p in validation.problems(dict(good, external={"service": "llm", "calls": 0})))
    assert any("belongs to a boundary" in p for p in validation.problems(dict(good, boundary=False)))


def test_recheck_asks_again_only_deterministic_answers():
    x = {"function": "two_opt", "args": {"D": [[0, 1, 9], [1, 0, 1], [1, 9, 0]], "walk": [0, 2, 1]}}
    good = dict(external.invoke("emulator", x, 1), call=1, input=x)
    bad = dict(good, output={"walk": [0, 2, 1], "length": 19})
    noisy = dict(good, behaviour="stochastic", output="anything")
    C = [{"coord": {"kind": "exec", "abstraction": "f"}, "payload": p} for p in (good, bad, noisy)]
    assert external.recheck(C) == [(1, "f", 1)]


def test_the_gpu_stand_in_is_exact_and_without_modal_credentials_is_an_error(monkeypatch):
    from ztes.external import gpu
    inst = {"D": [[0, 2, 9], [2, 0, 3], [9, 3, 0]], "A": [0, 0, 0], "B": [100, 100, 100], "PAIRS": [[2, 1]]}
    out, behaviour, prov, error = gpu.Adapter().invoke({"instance": inst, "time_limit": 1, "perms": [0, 3]})
    assert error == "" and [r["walk"] for r in out["results"]] == [[0, 2, 1], [0, 2, 1]]
    assert prov["backend"].startswith("stand-in")
    monkeypatch.setenv("ZTES_GPU", "modal")
    monkeypatch.delenv("MODAL_TOKEN_ID", raising=False)
    out, _, _, error = gpu.Adapter().invoke({"instance": inst, "time_limit": 1, "perms": [0]})
    assert out == {"results": []} and "MODAL_TOKEN_ID" in error


def test_the_records_of_gpu_tour_on_a_gpu_replay():
    import gzip
    import json
    from pathlib import Path
    from ztes.substrate.replay import verify
    path = Path(__file__).parent.parent / "examples" / "gpu-tour" / "results" / "ztes-runs.records.json.gz"
    with gzip.open(path, "rt", encoding="utf8") as f:
        runs = json.load(f)
    lengths = {}
    for name, C in runs.items():
        assert verify(C) == []
        lengths[name] = [e["payload"]["length"] for e in C if e["coord"].get("abstraction") == "best" and e["coord"].get("kind") == "exec"]
    assert lengths == {"n30-s101": [1242], "n200w40.003": [933]}


def test_the_hypothetical_service_specifications_are_well_formed():
    """docs/specs: a cloud-native service and an FPGA service that do not exist yet. Each describes
    itself as the HTTP convention requires, its boundary passes the validator, its example has the
    declared fields and a digest, and the example's answer is right by an independent computation."""
    import json
    from ztes.model import types, validation
    from ztes.model.ontological import OCCURRENCE
    specs = {p.stem: json.loads(p.read_text(encoding="utf8")) for p in sorted((ROOT / "docs" / "specs").glob("*.json"))}
    assert set(specs) == {"tour-check", "fpga-two-opt"}
    for name, s in specs.items():
        d = s["describe"]
        assert {"service", "version", "behaviour", "input", "output", "provenance", "empty", "note"} <= set(d)
        assert d["service"] == name and d["behaviour"] == "deterministic" and s["status"].startswith("hypothetical")
        assert all(types.valid(t) for t in list(d["input"].values()) + list(d["output"].values()))
        assert set(s["example"]["input"]) == set(d["input"]) and set(s["example"]["output"]) == set(d["output"]) == set(d["empty"])
        assert len(external.digest(s["example"]["input"])) == 64
        compiled = {"role": "ontology", "abstraction": s["abstraction"], "version": 1, "partial": True,
                    "criterion": s["abstraction"] + "/criterion.v1", "boundary": True, "inputs": {"context": {}},
                    "constants": {"CALLS": 4}, "external": s["ontology"]["external"], "body": {"result": "None"},
                    "returns": OCCURRENCE}
        assert validation.problems(compiled) == [] and s["ontology"]["external"]["service"] == name

    x, y = specs["tour-check"]["example"]["input"], specs["tour-check"]["example"]["output"]
    D, w = x["D"], x["walk"]
    t, late = 0, []
    for a, b in zip(w, w[1:] + [0]):
        t = max(t + D[a][b], x["A"][b])
        late += [b] if t > x["B"][b] else []
    pos = {c: k for k, c in enumerate(w)}
    assert y == {"feasible": not late and all(pos[p] < pos[q] for p, q in x["PAIRS"]),
                 "length": sum(D[a][b] for a, b in zip(w, w[1:] + [0])), "late": late,
                 "broken_pairs": [[p, q] for p, q in x["PAIRS"] if pos[p] > pos[q]]}

    x, y = specs["fpga-two-opt"]["example"]["input"], specs["fpga-two-opt"]["example"]["output"]
    D, w = x["D"], x["walk"]
    L = lambda v: sum(D[a][b] for a, b in zip(v, v[1:] + [v[0]]))
    moved = w[:y["i"]] + w[y["i"]:y["j"] + 1][::-1] + w[y["j"] + 1:]
    best = min(L(w[:i] + w[i:j + 1][::-1] + w[j + 1:]) - L(w) for i in range(1, len(w) - 1) for j in range(i + 1, len(w)))
    assert L(moved) - L(w) == y["delta"] == best
