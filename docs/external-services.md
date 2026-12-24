# External services: one convention for deterministic and stochastic computation

*Paper: §5.2 (boundary abstractions), S1.4, R2. Z₀ and the calculus are unchanged: an external
service is reached from the abstraction service, and Z₀ sees an occurrence like any other.*

The convention is the same for every kind of service; how the kinds differ (cloud-native services, FPGA
services, language models, GPU solvers, quantum processors) is in [service-classes.md](service-classes.md).

## 1. Purpose

Some computation is done outside the substrate: by a cloud service, an FPGA, a language model, a
quantum processor or simulator. To ZTES all of them are one thing, an **external service**, reached
by one convention, whose answer is the occurrence of a boundary abstraction (§5.2). What differs
between them is not the convention but the **behaviour**, which each answer declares:

| Behaviour | Examples | Replay from the record (R2) | Re-execution |
|---|---|---|---|
| deterministic | an HTTP (cloud-native) service, an FPGA, a quantum simulator with a seed | yes | yes: the same input gives the same output, and `external.recheck` can confirm it |
| stochastic | a language model, a quantum processor, a simulator without a seed | yes | no: a new call makes a new record |

Replay never calls a service: an admitted answer is evidence, and R2 re-judges it in C. The
behaviour decides only whether running the system again reproduces the answer. When an answer
arrives does not matter either: the abstraction is invoked, the answer is judged on the prefix the
invocation read, and Z₀ appends it or not, as for every candidate. An answer is data: an ontology
does not turn it into a specification that it carries, because a carried specification is code
executed in the process ([substrate](substrate.md#specifications-carried-by-a-candidate)).

## 2. The specification: an external boundary ontology

```json
{
  "boundary": true,
  "external": {"service": "llm", "calls": "CALLS"},
  "inputs": {"context": ["asked", "checks"]},
  "returns": "Answer"
}
```

with a body (here `ontology.v1.py`) that computes the **input** of the service from its bindings:

```python
def omega(asked, checks, CALLS, SYSTEM, REQUEST):
    return request(asked, checks, CALLS, SYSTEM, REQUEST)   # None (⊥): not yet
```

* `external.service` names the service; `external.calls` (a count, or the name of a constant)
  bounds the calls: after that many admitted answers the realization is ⊥.
* **The input comes from the horizon.** The body reads Cⁿ through its bindings, as every body does,
  so the question asked is a function of the record at the moment of the invocation. A body that
  returns None is ⊥: the service is not called. The input is plain JSON (a rational as text "p/q").
* **The occurrence** (`returns`) is the record `OCCURRENCE` of `ztes/model/ontological.py`:
  `{"call", "input", "input_sha256", "output", "service", "version", "behaviour", "provenance", "error"}`;
  in system.json it is declared once as a named type (e.g. `Answer`) with these fields, `input`,
  `output` and `provenance` of type `json`.
* **The criterion judges the answer** like any candidate (D2): the service proposes, the criterion
  admits. It usually requires the next call and an empty `error`.

`ztes check` refuses an external ontology without a body, with another return type, or with an
`external` field outside a boundary ontology.

## 3. What happens at an invocation

1. Z₀ asks the abstraction service for the realization on Cⁿ (step 3a), as for every abstraction.
2. The abstraction service (`ztes/service.py`) evaluates the body on Cⁿ. ⊥ ends the invocation.
3. It looks for an earlier answer to the same call with the same input (section 5); otherwise it
   calls the service and returns the answer as the occurrence.
4. τ judges it on the same Cⁿ (step 3b), and Z₀ appends it if τ admits it (step 3c).

**A refused answer leaves no event, as every refused candidate.** To the calculus an external
service is a multivalued ontology: it may give a different candidate at every invocation. An
answer that τ refuses, an error included, satisfied the ontology but not the criterion; it leaves no
event, and the abstraction waits until its horizon changes, when it is invoked again and the
service is called again with the input the new horizon gives (Axiom 0). Nothing in Z₀ or in the
agenda is special to external services. A system that wants every answer kept, refused or not,
admits every answer at the boundary and judges it in an abstraction of its own (`llm-tour`: `ask`
admits, `check` judges, `best` selects).

## 4. Replay and re-execution

* **R2, for every service:** the recorded answer has its declared type, its `input` is the one the
  body gives on its prefix and `input_sha256` is its digest, and the criterion admits it there. The
  service is never called.
* **Re-execution, for deterministic answers:** `ztes.external.recheck(C)` asks the service again
  with every recorded input whose behaviour was `deterministic` and lists the answers whose output
  differs: a defect of the service, not of the record.
* For stochastic answers re-execution is not claimed, and the documentation of a system that uses
  one says so.

## 5. Continuation and repetition read the record

A run that is continued, or a worker that is restarted, takes the answer of a call that its record
already holds (the same call number and `input_sha256`) from the payload, and calls the service only
beyond it. With `ZTES_FROM_RECORD=<directory of a record>` a whole run is repeated with the answers
of that record, without the service, as long as the inputs agree. No transcript or cache file is
needed: the record is the transcript.

A lost race between workers may cost one more call of the service; it never changes the record.

## 6. Where the service runs

An adapter runs in the process of the abstraction service. A service that runs elsewhere and speaks
the same convention over HTTP is named by the environment variable `ZTES_EXTERNAL_<NAME>` (its base
URL), e.g. `ZTES_EXTERNAL_LLM=http://gpu-box:8790`; the specification does not change. The
convention, for adapters served by `uvicorn --factory ztes.external:make_app` or by any other
server:

* `GET <base>/<name>/describe`: `{"service", "version", "behaviour", "input", "output",
  "provenance", "empty", "note"}`; `input` and `output` are types in the notation of system.json.
* `POST <base>/<name>/invoke` with `{"input", "input_sha256", "call"}`: the server recomputes the
  digest (canonical JSON: sorted keys, no spaces, UTF-8) and refuses a mismatch (400); it answers
  `{"output", "behaviour", "service", "version", "provenance", "error"}`. `behaviour` is stated for
  this call (a simulator with a seed answers `deterministic`). `error` is empty on success; a
  transport failure is reported as an error, which the criterion refuses.

Credentials (API keys, tokens of a cloud provider) are read by the adapter from the environment of
the process it runs in, and never appear in an input, an answer or the record.

## 7. Adapters provided (`ztes/external/`)

| Adapter | Behaviour | What it does |
|---|---|---|
| `llm` | stochastic | an OpenAI-compatible chat completion (`POST $LLM_BASE_URL/chat/completions`, model `$LLM_MODEL`, key `$LLM_API_KEY`); input `{"messages", "temperature", "max_tokens"}`, output `{"content"}` |
| `emulator` | deterministic | functions in software (`two_opt`) standing in for an HTTP service or an FPGA, labelled as such in every answer |
| `quantum` | stochastic, or deterministic with a seed | a state-vector simulator of up to 16 qubits (gates h, x, z, cx and the rotations rx, rz, rzn, angles as rationals of π) measured `shots` times, labelled as a stand-in |
| `gpu` | stochastic | NVIDIA cuOpt on a Modal GPU (`ZTES_GPU=modal`, credentials `MODAL_TOKEN_ID` and `MODAL_TOKEN_SECRET` from the environment), one call for several numberings of the cities at once; otherwise an exact CPU stand-in for at most nine cities, labelled as such. The example's `modal_app.py` also offers `solve_coords` (a TSPLIB tour from coordinates) and `solve_part` (an open path between two given cities) |
| `ibm` | stochastic | the same gate list on an IBM Quantum processor (Qiskit Runtime, Sampler); key and instance from `IBM_QUANTUM_TOKEN` and `IBM_QUANTUM_INSTANCE`; the provenance holds the back end, the job, the depth, the two-qubit gates and the quantum seconds |

How a quantum processor on a real device is used, and the examples: [quantum-services.md](quantum-services.md) and [`examples/quantum-sat`](../examples/quantum-sat/DESIGN.md).

An adapter is a class with `VERSION`, `describe()` and `invoke(input) → (output, behaviour,
provenance, error)`; adding a device means adding a class to `ADAPTERS`, not changing Z₀.

## 8. Example and tests

`examples/llm-tour`: a language model is asked four times for a tour; each request carries the best
feasible tour found so far, read from the record. `examples/llm-tour/stand_in.py` is an
OpenAI-compatible endpoint with four answers written by hand (not a language model, as every answer
it gives says), so that the example runs, and is pinned, without a provider. Tests:
`tests/test_external.py`.
