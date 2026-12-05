"""The language-model source (ztes/system/sources.py, kind "llm") and the example llm-tour.

A small server that speaks the OpenAI-compatible chat format stands in for a provider, so the tests
need no network and no key. What they show: an answer is asked once per occurrence and becomes
evidence when admitted; replay reads the answers in C and never calls the server; the key is sent
to the server and never recorded; a cache keeps the answers for a later re-execution; without an
endpoint the occurrence says so and is still recorded, and no tour is admitted from it.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from conftest import ROOT, quiet
from ztes.substrate.replay import verify
from ztes.substrate.store import MemoryStore, read
from ztes.system import sources
from ztes.system.system import System

EXAMPLE = ROOT / "examples" / "llm-tour"


class Provider:
    """An OpenAI-compatible endpoint on localhost that answers from a list, and logs every request."""

    def __init__(self, answers):
        self.answers, self.requests = list(answers), []
        provider = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                provider.requests.append({"path": self.path, "auth": self.headers.get("Authorization"), "body": body})
                text = provider.answers[(len(provider.requests) - 1) % len(provider.answers)]
                out = json.dumps({"model": body["model"] + "-served",
                                  "choices": [{"message": {"role": "assistant", "content": text}}],
                                  "usage": {"total_tokens": 7}}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(out)))
                self.end_headers()
                self.wfile.write(out)

            def log_message(self, *args):
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.server.shutdown()
        self.server.server_close()


def run(env, monkeypatch, store=None):
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    system, store = System(EXAMPLE), store or MemoryStore()
    system.run(store, log=quiet)
    return system, list(read(store))


def answers(C):
    return [e["payload"] for e in C if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == "ask"]


def values(C, a):
    return [e["payload"] for e in C if e["coord"]["kind"] == "exec" and e["coord"]["abstraction"] == a]


def test_a_model_is_asked_once_per_answer_and_replay_never_asks_it(monkeypatch, tmp_path):
    texts = ["[0, 1, 2, 3, 4, 5]", "Here it is: [0, 1, 3, 2, 4, 5].", "no idea", "[0, 1, 3, 5, 4, 2]"]
    with Provider(texts) as p:
        system, C = run({"LLM_BASE_URL": p.url, "LLM_MODEL": "toy", "LLM_API_KEY": "secret-key"}, monkeypatch)
        assert len(p.requests) == 4                               # CALLS answers, no more
    assert all(r["path"] == "/v1/chat/completions" and r["auth"] == "Bearer secret-key" for r in p.requests)
    assert p.requests[0]["body"]["model"] == "toy" and p.requests[0]["body"]["messages"][0]["role"] == "system"
    got = answers(C)
    assert [a["content"] for a in got] == texts and all(a["model"] == "toy-served" and a["tokens"] == 7 for a in got)
    assert "secret-key" not in json.dumps(C)                      # the key is never recorded
    assert [v["feasible"] for v in values(C, "check")] == [False, True, False, True]
    assert values(C, "best")[-1]["length"] == 100
    assert verify(C) == [] and verify(C, judgments_only=True) == []   # the server is down: replay needs only C


def test_the_cache_makes_a_second_run_identical_without_the_model(monkeypatch, tmp_path):
    cache = tmp_path / "answers-live.jsonl"
    texts = ["[0, 3, 1, 4, 2, 5]", "[0, 1, 3, 2, 4, 5]", "[0, 1, 3, 4, 2, 5]", "[0, 1, 3, 5, 4, 2]"]
    env = {"LLM_BASE_URL": "", "LLM_MODEL": "toy", "LLM_CACHE": str(cache)}
    with Provider(texts) as p:
        env["LLM_BASE_URL"] = p.url
        _, first = run(env, monkeypatch)
        assert len(p.requests) == 4
    assert len(cache.read_text().splitlines()) == 4
    _, second = run({**env, "LLM_BASE_URL": "http://127.0.0.1:9/v1"}, monkeypatch)   # nothing listens there
    assert second == first


def test_without_an_endpoint_the_answer_says_so_and_no_tour_is_admitted(monkeypatch):
    system, C = run({"LLM_BASE_URL": "", "LLM_MODEL": "toy"}, monkeypatch)
    got = answers(C)
    assert len(got) == 4 and all(a["content"] == "" and a["error"].startswith("no endpoint") for a in got)
    assert values(C, "best") == [] and verify(C) == []


def test_the_transcript_needs_no_model_and_names_its_stand_ins(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    monkeypatch.delenv("LLM_CACHE", raising=False)
    system, C = run({}, monkeypatch)
    assert all(a["model"].startswith("stand-in") for a in answers(C))
    assert [b["length"] for b in values(C, "best")] == [156, 100]


def test_a_restarted_worker_passes_answers_without_asking():
    src = sources.LLMSource(messages=[{"role": "user", "content": "x"}], calls=3, base_url="")
    src.skip(2)
    occ = src.next()
    assert occ["call"] == 3 and src.next() is None


@pytest.mark.parametrize("bad, why", [
    ({"llm": {"calls": 2}}, "messages"),
    ({"llm": {"messages": [{"role": "user", "content": "x"}], "seed": 1}}, "does not know"),
    ({"llm": {"messages": [{"role": "user", "content": "x"}], "calls": 0}}, "positive"),
])
def test_a_wrong_declaration_is_reported(bad, why):
    problems = sources.problems({"ask": bad}, ["ask"])
    assert problems and why in problems[0]
