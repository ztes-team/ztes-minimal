"""Adapter llm: a language model in the OpenAI-compatible chat format (stochastic).

Input:  {"messages": [{"role": …, "content": …}, …], "temperature": integer or "p/q", "max_tokens": integer,
         "reasoning_effort": text (optional), "cache_key": text (optional)}
        (a value in C is exact, so a temperature of 0.7 is written "7/10"). reasoning_effort and cache_key,
        when given, are part of the recorded input and win over the environment; cache_key is sent to
        OpenAI as prompt_cache_key. Other fields of the input are recorded and not sent.
Output: {"content": text}
Provenance: the model that answered, the tokens used, and of them the prompt, cached, completion and
reasoning tokens where the provider reports them.

The endpoint, the model and the key are read from the environment of the process that runs the
adapter (LLM_BASE_URL, e.g. http://localhost:11434/v1 or https://api.openai.com/v1; LLM_MODEL;
LLM_API_KEY); none of them is part of an answer. LLM_REASONING_EFFORT (e.g. "low"), if set, is sent
as "reasoning_effort" (as {"reasoning": {"effort": …}} to OpenRouter) to models that reason before answering, so that the reasoning does not use
up max_tokens ("none" switches reasoning off at OpenRouter and DeepSeek); at OpenAI max_tokens is sent as
max_completion_tokens. A model that refuses the temperature asked for is asked again without it, and
the provenance says so; it is recorded in the provenance. A provider that answers 429 (rate limit) is waited
for, as long as it says (Retry-After) and at most LLM_RATE_WAIT seconds in all (default 180). Without an endpoint the answer is an error, which
is recorded as such if the criterion admits it.
"""
import json
import os
from fractions import Fraction
import time
import urllib.error
import urllib.request


def _seconds(value):
    """Seconds to wait from a Retry-After header (a number of seconds); 10 if absent or unreadable."""
    try:
        return max(1.0, float(value))
    except (TypeError, ValueError):
        return 10.0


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
        request = {"model": model, "messages": x["messages"], "temperature": float(Fraction(x.get("temperature", 0))),
                   "max_tokens": x.get("max_tokens", 512)}
        if "api.openai.com" in base:                     # OpenAI's models that reason take only this name
            request["max_completion_tokens"] = request.pop("max_tokens")
        effort = x.get("reasoning_effort") or os.environ.get("LLM_REASONING_EFFORT", "")
        if x.get("cache_key") and "api.openai.com" in base:
            request["prompt_cache_key"] = x["cache_key"]
            # OpenAI caches a shared prefix only up to a breakpoint, and places one implicitly at the end of
            # the leading developer messages, not of a system message: the system message is sent as one
            request["messages"] = [dict(m, role="developer") if m["role"] == "system" else m for m in x["messages"]]
        if effort and "openrouter.ai" in base:            # OpenRouter's own form; others take the OpenAI form
            request["reasoning"] = {"enabled": False} if effort == "none" else {"effort": effort}
        elif effort == "none" and "api.deepseek.com" in base:   # DeepSeek: thinking switched off
            request["thinking"] = {"type": "disabled"}
        elif effort:
            request["reasoning_effort"] = effort
        body = json.dumps(request).encode("utf8")
        headers = {"Content-Type": "application/json", "User-Agent": f"ztes-minimal/{self.VERSION}"}
        if os.environ.get("LLM_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["LLM_API_KEY"]
        error, waited, budget = "", 0.0, float(os.environ.get("LLM_RATE_WAIT", "180"))
        prov = {"model": model} | ({"reasoning_effort": effort} if effort else {}) \
            | ({"system_sent_as": "developer"} if "prompt_cache_key" in request else {})
        attempt = 0
        while attempt < 3:
            try:
                req = urllib.request.Request(base + "/chat/completions", data=body, headers=headers)
                with urllib.request.urlopen(req, timeout=float(os.environ.get("LLM_TIMEOUT", "120"))) as r:
                    out = json.loads(r.read().decode("utf8"))
                content = out["choices"][0]["message"].get("content") or ""
                usage = out.get("usage") or {}
                tokens = int(usage.get("total_tokens", 0) or 0)
                detail = {"prompt_tokens": int(usage.get("prompt_tokens", 0) or 0),
                          "completion_tokens": int(usage.get("completion_tokens", 0) or 0),
                          "cached_tokens": int((usage.get("prompt_tokens_details") or {}).get("cached_tokens", 0) or 0),
                          "reasoning_tokens": int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0) or 0)}
                return {"content": content}, "stochastic", prov | {"model": out.get("model") or model, "tokens": tokens} | detail, ""
            except urllib.error.HTTPError as e:            # the provider's own words say why
                said = e.read()[:400].decode("utf8", "replace")
                error = f"HTTP {e.code}: {said[:200].strip()}"
                if e.code == 400 and "temperature" in said and "temperature" in request:
                    request.pop("temperature")            # the model takes only its default; said so in the provenance
                    prov["temperature"] = "not sent: the model takes only its default"
                    body = json.dumps(request).encode("utf8")
                    continue
                if e.code == 429 and waited < budget:      # a rate limit: wait as long as the provider says
                    pause = min(_seconds(e.headers.get("Retry-After")), budget - waited)
                    time.sleep(pause)
                    waited += pause
                    continue
            except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as e:
                error = f"{type(e).__name__}: {e}"[:300]
            attempt += 1
            time.sleep(0.5 * attempt)
        return self.EMPTY, "stochastic", prov, error
