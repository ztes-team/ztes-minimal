"""Adapter llm: a language model in the OpenAI-compatible chat format (stochastic).

Input:  {"messages": [{"role": …, "content": …}, …], "temperature": integer or "p/q", "max_tokens": integer}
        (a value in C is exact, so a temperature of 0.7 is written "7/10")
Output: {"content": text}
Provenance: the model that answered and the tokens used.

The endpoint, the model and the key are read from the environment of the process that runs the
adapter (LLM_BASE_URL, e.g. http://localhost:11434/v1 or https://api.openai.com/v1; LLM_MODEL;
LLM_API_KEY); none of them is part of an answer. Without an endpoint the answer is an error, which
is recorded as such if the criterion admits it.
"""
import json
import os
from fractions import Fraction
import time
import urllib.error
import urllib.request


class Adapter:
    VERSION = "1"
    EMPTY = {"content": ""}

    def describe(self):
        return {"service": "llm", "version": self.VERSION, "behaviour": "stochastic",
                "input": {"record": {"messages": {"list": {"record": {"role": "text", "content": "text"}}},
                                     "temperature": "integer or text p/q", "max_tokens": "integer"}},
                "output": {"record": {"content": "text"}}, "provenance": ["model", "tokens"], "empty": self.EMPTY,
                "note": "OpenAI-compatible chat completion (POST <LLM_BASE_URL>/chat/completions)"}

    def invoke(self, x):
        base = os.environ.get("LLM_BASE_URL", "").rstrip("/")
        model = os.environ.get("LLM_MODEL", "")
        if not base:
            return self.EMPTY, "stochastic", {"model": model}, "no endpoint: set LLM_BASE_URL and LLM_MODEL (and LLM_API_KEY) where the service runs"
        body = json.dumps({"model": model, "messages": x["messages"], "temperature": float(Fraction(x.get("temperature", 0))),
                           "max_tokens": x.get("max_tokens", 512)}).encode("utf8")
        headers = {"Content-Type": "application/json"}
        if os.environ.get("LLM_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["LLM_API_KEY"]
        error = ""
        for attempt in range(3):
            try:
                req = urllib.request.Request(base + "/chat/completions", data=body, headers=headers)
                with urllib.request.urlopen(req, timeout=float(os.environ.get("LLM_TIMEOUT", "120"))) as r:
                    out = json.loads(r.read().decode("utf8"))
                content = out["choices"][0]["message"].get("content") or ""
                tokens = int((out.get("usage") or {}).get("total_tokens", 0) or 0)
                return {"content": content}, "stochastic", {"model": out.get("model") or model, "tokens": tokens}, ""
            except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as e:
                error = f"{type(e).__name__}: {e}"[:300]
                time.sleep(0.5 * (attempt + 1))
        return self.EMPTY, "stochastic", {"model": model}, error
