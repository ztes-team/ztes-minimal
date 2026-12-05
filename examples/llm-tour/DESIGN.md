# A language model as an external service: design (step 0)

*Paper: §5.2 (boundary abstractions), S1.4 and R2; the companion paper uses the same pattern for its language model as proposer. Tags: [C] epistemic, [ω] ontological, [τ] eschatological (see the README).*

**What this example adds.** After `aco-draw`: an external boundary abstraction (docs/external-services.md) whose occurrences are the answers of a language model, asked in the OpenAI-compatible chat format with a request written from the record. The answers are not reproducible by asking again, and need not be: once admitted they are evidence, replay reads them in C and never calls the model, and only a tour that the criterion recomputes as feasible is admitted as a tour.

## 1. Problem

Eight cities with an asymmetric matrix D, a time window [A[j], B[j]] at every city (waiting
allowed), and one precedence pair: city 5 before city 1. Find a short feasible tour from city 0. Of
the 5,040 tours from city 0, 8 are feasible, and the shortest has length 158:
0 4 6 5 1 3 7 2 (the next is 175). The instance is small on purpose, so that every claim about it
can be checked by enumeration, and tight enough that a model makes mistakes.

A language model is asked for a tour, CALLS = 6 times. Each request is numbered and carries what
the record holds: the verdict on the previous answer, with its reason when the answer is
infeasible (a window missed, a pair in the wrong order, no tour), and the best feasible tour so far,
with the request to give a shorter one. What the model answers is outside the calculus: it may be a
feasible tour, an infeasible one, or no tour at all.

## 2. Decomposition into binary relations

| Relation | Meaning | Kind |
|---|---|---|
| ask | the k-th answer of the model to the request written from the verdicts so far | not computed from C (the request is) |
| answer k ↦ verdict k | the walk written in the answer, whether it is a feasible tour, its length, and if not, why | function |
| verdicts ↦ best | the shortest feasible tour among the verdicts, if it improves the best | function |

As with the draws of `aco-draw`, the one relation that is not a function of the record becomes a
boundary occurrence; everything after it is computed from the record.

## 3. Lifting: the abstractions

| Abstraction | [ω] candidate | [τ] criterion | Horizon |
|---|---|---|---|
| `ask` | external boundary (service `llm`): the answer to the request that the body writes (`request` in `lib.py`); ⊥ while the last answer has no verdict, and after CALLS answers | the next call, while fewer than CALLS answers are recorded, given without an error; any content | `ask`, `check` |
| `check` | the verdict on answer k + 1: the walk it writes (`parse_walk`), feasibility, length and reason (`evaluate`); ⊥ until that answer is recorded | the walk is the one written in the recorded answer, and feasibility, length and reason are recomputed from the data | `ask`, `check` |
| `best` | the shortest feasible verdict, if shorter than the recorded best | a feasible verdict of the record, recomputed, shorter than the best | `check`, `best` |

## 4. Design decisions and what they illustrate

- **The model is a proposer, not a judge (D2).** `ask` admits any answer the service gave without
  an error: what is admitted is the fact that the model said it. Whether the tour is feasible is
  decided by the criterion of `check`, which recomputes it from D, A, B and the pairs, and by the
  criterion of `best`. An infeasible or unreadable answer is recorded with its verdict and never
  becomes a tour.
- **The request comes from the horizon.** The body of `ask` reads every verdict and writes into the
  request the verdict on the previous answer, with its reason, and the best feasible tour so far; it is ⊥ until the last answer has its verdict, so every
  request is written from a record that holds every earlier verdict. Replay checks that each
  recorded request is the one the body gives on its prefix.
- **An error leaves no event.** An answer with an error (no endpoint, a failed call) is refused by
  the criterion of `ask`, as any refused candidate: nothing is recorded, and `ask` waits until its
  horizon changes. Without a model named, the run ends after its specifications.
- **Replay reads the answers in C.** R2 re-judges every answer and re-derives every verdict and
  every best from the record. It never calls the model, so it gives the same result offline, years
  later, or after the model has changed.
- **Replay is not re-execution.** Running the system again calls the model again, and its answers
  may differ, even at temperature 0: the service declares itself `stochastic`. That is a new record,
  with its own replay; the evidence of a run is its record, not the possibility of producing it
  again. A run continued, or repeated with `ZTES_FROM_RECORD`, takes the answers of a record from
  its payloads instead of asking again.
- **The request is named by its digest, the key is not recorded.** Every answer carries the input,
  its SHA-256, and the model that answered (provenance). The key is read from the environment of the
  process that calls the model and is never part of an answer.
- **A stand-in makes the run repeatable without a model.** `stand_in.py` is an OpenAI-compatible
  endpoint with six answers written by hand, chosen by the number of the request: a feasible tour
  of length 242, one that misses the window of city 3, one that breaks the precedence, an answer with
  no tour, a feasible tour of length 175, and the optimal tour. Every answer it gives says that it is not a language model. The tests start it (conftest),
  and the pinned record is taken with it.

## 5. Plan

Phases 1 and 2; phase 3 until terminal; one KPI step.

To ask a model, use `live.py` with a keys file (lines `GROQ_API_KEY=…`, `OPENROUTER_API_KEY=…`):

```bash
python examples/llm-tour/live.py groq       --keys llm.env --out runs/groq-1
python examples/llm-tour/live.py openrouter --keys llm.env --out runs/openrouter-1
```

It runs the system with the provider (Groq: `openai/gpt-oss-120b`; OpenRouter: a free model,
`--model` for another), prints every call with its verdict and reason and the best so far, replays
the record without the service, and runs the system again from the record (`ZTES_FROM_RECORD`)
without the service, which gives the same record. The key is placed in the environment of that
process only, never printed and never recorded. `python -m ztes run examples/llm-tour` with
`LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY` set does step 1 alone.

For the expected end below, use the stand-in instead:

```bash
python examples/llm-tour/stand_in.py 8765 &
LLM_BASE_URL=http://127.0.0.1:8765/v1 LLM_MODEL=stand-in python -m ztes run examples/llm-tour
```

## 6. Expected end

With the stand-in: 24 events. `ask`, `check` and `best` end in permanent wait. Six answers, six
verdicts (feasible 242; window of city 3 missed; precedence broken; no tour; feasible 175; feasible
158), and under the agenda two bests, 242 and then 158, the optimum: the sixth answer is asked as
soon as the fifth verdict is recorded, before `best` is invoked again. Under any schedule the last
best has length 158.

With a model, the number of answers is CALLS; everything else depends on what it answers. With no
model named, 10 events and no answer among them: the first answer is an error and is refused.

## 7. Files

`system.json` (abstractions, types, constants with the request, plan, expect), `lib.py`
(`parse_walk`, `evaluate`, `request`), `stand_in.py` (the stand-in endpoint), `live.py` (a run with
a real model, its replay and its repetition from the record), and the
specifications of `ask`, `check` and `best` in `abstractions/`.

## 8. Execution indicators (KPI)

The profile of each abstraction: invoked, admitted, Not Yet, false. With the stand-in, `ask` is
admitted six times; it is Not Yet while an answer waits for its verdict and after CALLS answers.
