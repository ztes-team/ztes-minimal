"""External services: one convention for computation outside the substrate.   Paper: §5.2, S1.4, R2

A boundary abstraction (§5.2) whose ontology declares "external" is bound, at each invocation, to
the answer of an external service: a cloud service, an FPGA, a language model, a quantum processor
or simulator. To the calculus such a service is a multivalued ontology; to ZTES all of them are
reached in one way, documented in docs/external-services.md:

  * the body of the boundary ontology computes the input from its bindings on Cⁿ (the horizon of
    the invocation) and from its constants and helpers, as any body does;
  * the abstraction service (ztes/service.py) calls the service named in "external" with that
    input and its SHA-256, and binds the answer to the invocation as its occurrence;
  * the answer declares its behaviour, deterministic or stochastic; once admitted it is evidence,
    and replay (R2) re-judges it in C and never calls the service. Re-execution reproduces a
    deterministic answer and not a stochastic one.

An answer that τ refuses leaves no event, like every refused candidate of a multivalued ontology:
the abstraction waits until its horizon changes and is then invoked, and the service called, again.

Adapters run in the process of the abstraction service (llm, emulator, quantum). A service that
runs elsewhere and speaks the same convention is named by the environment variable
ZTES_EXTERNAL_<NAME> (its base URL); keys and endpoints of providers are read by the adapters from
their own environment and are never part of an answer.
"""
import hashlib
import json
import os

from ..model import SpecError, types
from ..model.ontological import calls, external_input
from ..substrate.store import read
from . import emulator, gpu, ibm, llm, quantum

ADAPTERS = {"llm": llm.Adapter(), "emulator": emulator.Adapter(), "quantum": quantum.Adapter(), "ibm": ibm.Adapter(), "gpu": gpu.Adapter()}


def digest(x):
    """SHA-256 of the canonical JSON of x (sorted keys, no spaces, UTF-8)."""
    return hashlib.sha256(types.canon(x).encode("utf8")).hexdigest()


def describe(name):
    """The description of a service: GET <url>/<name>/describe, or the local adapter's."""
    url = os.environ.get(f"ZTES_EXTERNAL_{name.upper()}")
    if url:
        import httpx
        return httpx.get(f"{url.rstrip('/')}/{name}/describe", timeout=30).json()
    return ADAPTERS[name].describe()


def invoke(name, payload_input, call):
    """One call of service `name`: {"output", "behaviour", "service", "version", "provenance", "error"}."""
    sha = digest(payload_input)
    url = os.environ.get(f"ZTES_EXTERNAL_{name.upper()}")
    if url:
        import httpx
        try:
            r = httpx.post(f"{url.rstrip('/')}/{name}/invoke",
                           json={"input": payload_input, "input_sha256": sha, "call": call}, timeout=300)
            return r.json()
        except httpx.HTTPError as x:
            d = describe_safe(name)
            return {"output": d.get("empty"), "behaviour": d.get("behaviour", "stochastic"), "service": name,
                    "version": d.get("version", "?"), "provenance": {}, "error": f"{type(x).__name__}: {x}"[:300]}
    return local(name, payload_input)


def local(name, payload_input):
    """One call of the adapter `name` of this process (the server of make_app never forwards)."""
    if name not in ADAPTERS:
        return {"output": None, "behaviour": "stochastic", "service": name, "version": "?", "provenance": {},
                "error": f"no adapter {name!r} here and no ZTES_EXTERNAL_{name.upper()}"}
    a = ADAPTERS[name]
    output, behaviour, provenance, error = a.invoke(payload_input)
    return {"output": output, "behaviour": behaviour, "service": name, "version": a.VERSION,
            "provenance": provenance, "error": error}


def describe_safe(name):
    try:
        return describe(name)
    except Exception:
        return {}


def earlier(store, C, a, call, sha):
    """An answer the record already holds for this call (a continued run, a restarted worker), or one
    of the earlier record named by ZTES_FROM_RECORD: the payload, or None."""
    for e in read(store)[len(C):]:
        p = e["payload"]
        if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a and isinstance(p, dict) \
                and p.get("call") == call and p.get("input_sha256") == sha:
            return p
    path = os.environ.get("ZTES_FROM_RECORD")
    if path:
        from ..substrate.store import DiskStore
        for e in read(DiskStore(path)):
            p = e["payload"]
            if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a and isinstance(p, dict) \
                    and p.get("call") == call and p.get("input_sha256") == sha:
                return p
    return None


def occurrence(store, C, s):
    """The occurrence of one invocation of the boundary abstraction of s on the prefix C, or None (⊥):
    ⊥ when the horizon of its body is incomplete, when its body gives no input, or when the calls
    declared in "external" are used up (counted in C, so the same in every process)."""
    name, a = s["external"]["service"], s["abstraction"]
    k = sum(1 for e in C if e["coord"].get("kind") == "exec" and e["coord"].get("abstraction") == a)
    limit = calls(s)
    if limit is not None and k >= limit:
        return None
    payload_input = external_input(C, s)
    if payload_input is None:
        return None
    try:
        exact = json.loads(types.canon(payload_input)) == payload_input
    except (TypeError, ValueError):
        exact = False
    if not exact:
        raise SpecError(f"{a}/ontology: the input of an external service is plain JSON (integers, text, "
                        f"booleans, lists, records; a rational as text \"p/q\")")
    sha = digest(payload_input)
    got = earlier(store, C, a, k + 1, sha)
    if got is not None:
        return got
    r = invoke(name, payload_input, k + 1)
    prov = r.get("provenance") or {}
    return {"call": k + 1, "input": payload_input, "input_sha256": sha, "output": r.get("output"),
            "service": str(r.get("service", name)), "version": str(r.get("version", "?")),
            "behaviour": str(r.get("behaviour", "stochastic")),
            "provenance": json.loads(types.canon(prov)) if isinstance(prov, dict) else {},
            "error": str(r.get("error") or "")}


def make_app():
    """The convention over HTTP for the adapters of this process: GET /<name>/describe and
    POST /<name>/invoke, so that a service can run on another machine (ZTES_EXTERNAL_<NAME>)."""
    from fastapi import Body, FastAPI, HTTPException
    app = FastAPI(title="ztes external services")

    @app.get("/{name}/describe")
    def _describe(name: str):
        if name not in ADAPTERS:
            raise HTTPException(404, f"no adapter {name}")
        return ADAPTERS[name].describe()

    @app.post("/{name}/invoke")
    def _invoke(name: str, input=Body(), input_sha256: str = Body(), call: int = Body(0)):
        if name not in ADAPTERS:
            raise HTTPException(404, f"no adapter {name}")
        if digest(input) != input_sha256:
            raise HTTPException(400, "input_sha256 does not match the input")
        return local(name, input)

    return app


def recheck(C):
    """Re-execution check of a record: every admitted answer that its service called deterministic
    is asked for again with its recorded input. Returns [(position, abstraction, call)] for each answer
    whose output now differs (empty: reproduced). Stochastic answers are not asked again; replay (R2)
    never needs this."""
    out = []
    for n, e in enumerate(C):
        p = e["payload"]
        if e["coord"].get("kind") == "exec" and isinstance(p, dict) and p.get("behaviour") == "deterministic" \
                and {"input", "output", "service", "call"} <= set(p):
            r = invoke(p["service"], p["input"], p["call"])
            if r.get("output") != p["output"]:
                out.append((n, e["coord"]["abstraction"], p["call"]))
    return out
