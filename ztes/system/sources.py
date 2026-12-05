"""Occurrences for boundary abstractions: what the environment supplies to an invocation.   Paper: §5.2, S1.4

A boundary abstraction does not compute its candidate from C: the candidate is an occurrence
bound to the invocation, and it becomes a fact of the record only by being admitted. This module
supplies such occurrences during phase 3. system.json declares them:

    "sources": {"draw": {"random": {"seed": 1, "size": 11, "below": 1000000}}}

    random    a list of `size` integers in [0, below), from a generator defined here in full, so
              that the same seed gives the same occurrences on every platform. The seed belongs
              to the environment, not to any specification: what was drawn is in C, and replay
              (R2) reads the recorded draws and never consults the source.

    llm       one answer of a language model per occurrence, requested in the OpenAI-compatible
              chat format (POST <base_url>/chat/completions), which most providers and local
              servers accept. The occurrence is a record: the number of the call, the model that
              answered, the SHA-256 of the request, the text of the answer, its tokens, and an
              error (empty when the call succeeded). The answer is not reproducible by calling
              again, and need not be: like a draw, it is evidence once admitted, and replay reads
              it in C and never calls the model. The API key is read from the environment and is
              never part of an occurrence.

A source is part of the run, not of the calculus: Z₀ sees only the occurrence it is given.
"""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

MASK = (1 << 64) - 1


class RandomSource:
    """SplitMix64: a small, fully specified generator (Steele, Lea, Flood 2014)."""

    def __init__(self, seed, size, below):
        """A generator from `seed`; each occurrence is `size` integers below `below`."""
        self.state, self.size, self.below = seed & MASK, size, below

    def _next64(self):
        """The next 64-bit output: the state advances by the golden-ratio constant and is mixed."""
        self.state = (self.state + 0x9E3779B97F4A7C15) & MASK
        z = self.state
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK
        return z ^ (z >> 31)

    def next(self):
        """One occurrence: `size` integers in [0, below)."""
        return [self._next64() % self.below for _ in range(self.size)]


class LLMSource:
    """Answers of a language model in the OpenAI-compatible chat format.

    messages     the chat messages of every request, as in the format ([{"role": ..., "content": ...}])
    model        the model to ask; "" or absent: the environment variable LLM_MODEL
    base_url     e.g. https://api.openai.com/v1 or http://localhost:11434/v1 (Ollama); "" or
                 absent: the environment variable LLM_BASE_URL
    api_key_env  the environment variable that holds the key (default LLM_API_KEY); no key: none sent
    temperature, max_tokens, timeout (seconds)
    calls        the most calls of one run; after them every invocation is Not Yet (no occurrence)
    transcript   a JSON-lines file of answers already given, read and never written: an answer is
                 taken from it when its request and call number match, without calling the model.
                 It serves re-execution, for example of a run made earlier or of the tests; replay
                 never needs it.
    cache        a JSON-lines file where every new answer is appended (put-if-absent); the
                 environment variable LLM_CACHE gives one when the system declares none.

    The request is fixed by the system (messages, model, temperature, max_tokens), so its SHA-256
    names it; with the number of the call it is the key of the transcript and of the cache.
    """

    def __init__(self, messages, model="", base_url="", api_key_env="LLM_API_KEY", temperature=0.0,
                 max_tokens=512, timeout=60.0, calls=1, transcript=None, cache=None, base=None):
        self.messages, self.temperature, self.max_tokens = messages, temperature, max_tokens
        self.model = model or os.environ.get("LLM_MODEL", "")
        self.base_url = (base_url or os.environ.get("LLM_BASE_URL", "")).rstrip("/")
        self.key = os.environ.get(api_key_env, "")
        self.timeout, self.limit, self.calls = timeout, calls, 0
        where = Path(base) if base else Path(".")
        self.answers = {}
        for name in (transcript, cache or os.environ.get("LLM_CACHE")):
            if name and (where / name).exists():
                for line in (where / name).read_text(encoding="utf8").splitlines():
                    if line.strip():
                        a = json.loads(line)
                        self.answers.setdefault((a["request_sha256"], a["call"]), a)
        self.cache = where / (cache or os.environ.get("LLM_CACHE")) if (cache or os.environ.get("LLM_CACHE")) else None

    def request(self):
        """The body of every request (the key is not part of it)."""
        return {"model": self.model, "messages": self.messages, "temperature": self.temperature,
                "max_tokens": self.max_tokens}

    def digest(self):
        text = json.dumps(self.request(), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(text.encode("utf8")).hexdigest()

    def skip(self, n):
        """Pass n calls whose answers the record already holds (a restarted worker), without calling."""
        self.calls += n

    def ask(self):
        """One call of the model: (model, content, tokens, error)."""
        if not self.base_url:
            return self.model, "", 0, "no endpoint: set LLM_BASE_URL (and LLM_MODEL, LLM_API_KEY), or give a transcript"
        body = json.dumps(self.request()).encode("utf8")
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = "Bearer " + self.key
        error = ""
        for attempt in range(3):
            try:
                req = urllib.request.Request(self.base_url + "/chat/completions", data=body, headers=headers)
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    out = json.loads(r.read().decode("utf8"))
                content = out["choices"][0]["message"].get("content") or ""
                tokens = int((out.get("usage") or {}).get("total_tokens", 0) or 0)
                return out.get("model") or self.model, content, tokens, ""
            except (urllib.error.URLError, OSError, ValueError, KeyError, IndexError) as x:
                error = f"{type(x).__name__}: {x}"[:300]
                time.sleep(0.5 * (attempt + 1))
        return self.model, "", 0, error

    def next(self):
        """The occurrence of the next call, or None once `calls` answers have been given."""
        if self.calls >= self.limit:
            return None
        self.calls += 1
        sha = self.digest()
        got = self.answers.get((sha, self.calls))
        if got is not None:
            model, content, tokens, error = got["model"], got["content"], got.get("tokens", 0), got.get("error", "")
        else:
            model, content, tokens, error = self.ask()
            if self.cache is not None and not error:
                entry = {"request_sha256": sha, "call": self.calls, "model": model, "content": content,
                         "tokens": tokens, "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
                self.answers.setdefault((sha, self.calls), entry)
                with self.cache.open("a", encoding="utf8") as f:
                    f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return {"call": self.calls, "model": model, "request_sha256": sha, "content": content,
                "tokens": tokens, "error": error}


KINDS = {"random": RandomSource, "llm": LLMSource}


def problems(declared, abstractions):
    """What is wrong with the "sources" of a system.json (empty: nothing)."""
    out = []
    for a, d in declared.items():
        if a not in abstractions:
            out.append(f"sources: {a} is not an abstraction of the system")
        elif not (isinstance(d, dict) and len(d) == 1 and next(iter(d)) in KINDS):
            out.append(f"sources: {a} must be one of {sorted(KINDS)} with its parameters")
        elif "llm" in d:
            p = d["llm"]
            allowed = {"messages", "model", "base_url", "api_key_env", "temperature", "max_tokens",
                       "timeout", "calls", "transcript", "cache"}
            if not (isinstance(p, dict) and isinstance(p.get("messages"), list) and p["messages"]
                    and all(isinstance(m, dict) and isinstance(m.get("content"), str) for m in p["messages"])):
                out.append(f'sources: {a}: llm needs "messages", a non-empty list of chat messages')
            elif set(p) - allowed:
                out.append(f"sources: {a}: llm does not know {sorted(set(p) - allowed)}")
            elif not (isinstance(p.get("calls", 1), int) and p.get("calls", 1) > 0):
                out.append(f'sources: {a}: llm "calls" must be a positive integer')
        else:
            p = d["random"]
            if not (isinstance(p, dict) and all(isinstance(p.get(f), int) and not isinstance(p.get(f), bool)
                                                for f in ("seed", "size", "below")) and p["size"] > 0 and p["below"] > 0):
                out.append(f'sources: {a}: random needs integers "seed", "size" > 0 and "below" > 0')
    return out


def make(declared, base=None):
    """A fresh source for every declared abstraction: each run starts from its seeds. base: the
    directory of the system, against which the files of a source are read."""
    out = {}
    for a, d in declared.items():
        for kind, params in d.items():
            out[a] = KINDS[kind](**params, base=base) if kind == "llm" else KINDS[kind](**params)
    return out
