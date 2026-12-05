# A language model as a source of proposals: design (step 0)

*Paper: §5.2 (boundary abstractions), S1.4 and R2; the companion paper uses the same pattern for its language model as proposer. Tags: [C] epistemic, [ω] ontological, [τ] eschatological (see the README).*

**What this example adds.** After `aco-draw`: a source whose occurrences are the answers of a language model, asked in the OpenAI-compatible chat format. The answers are not reproducible by asking again, and need not be: once admitted they are evidence, replay reads them in C and never calls the model, and only a tour that the criterion recomputes as feasible is admitted as a tour.

## 1. Problem

Six cities with an asymmetric matrix D, a time window [A[j], B[j]] at every city (waiting allowed),
and one precedence pair: city 3 before city 2. Find a short feasible tour from city 0. Of the 120
tours from city 0, 10 are feasible, and the shortest has length 100: 0 1 3 5 4 2. The instance is
small on purpose, so that every claim about it can be checked by hand.

A language model is asked for a tour, CALLS = 4 times, with the same request. What it answers is
outside the calculus: it may be a feasible tour, an infeasible one, or no tour at all.

## 2. Decomposition into binary relations

| Relation | Meaning | Kind |
|---|---|---|
| ask | the k-th answer of the model to the request | not computed from C |
| answer k ↦ verdict k | the walk written in the answer, and whether it is a feasible tour, with its length | function |
| verdicts ↦ best | the shortest feasible tour among the verdicts, if it improves the best | function |

As with the draws of `aco-draw`, the one relation that is not a function of the record becomes a
boundary occurrence; everything after it is computed from the record.

## 3. Lifting: the abstractions

| Abstraction | [ω] candidate | [τ] criterion | Horizon |
|---|---|---|---|
| `ask` | boundary: the answer of the invocation, from the source declared in `system.json` | the next call, while fewer than CALLS answers are recorded; any content | `ask` |
| `check` | the verdict on answer k + 1: the walk it writes (`parse_walk`), feasibility and length (`evaluate`); ⊥ until that answer is recorded | the walk is the one written in the recorded answer, and feasibility and length are recomputed from the data | `ask`, `check` |
| `best` | the shortest feasible verdict, if shorter than the recorded best | a feasible verdict of the record, recomputed, shorter than the best | `check`, `best` |

## 4. Design decisions and what they illustrate

- **The model is a source, not a judge (D2).** `ask` admits any answer: what is admitted is the
  fact that the model said it. Whether the tour is feasible is decided by the criterion of `check`,
  which recomputes it from D, A, B and the pairs, and by the criterion of `best`. An infeasible or
  unreadable answer is recorded with its verdict and never becomes a tour.
- **Replay reads the answers in C.** R2 re-judges every answer and re-derives every verdict and
  every best from the record. It never calls the model, so it gives the same result offline, years
  later, or after the model has changed.
- **Replay is not re-execution.** Running the system again calls the model again, and its answers
  may differ, even at temperature 0. That is a new record, with its own replay; the evidence of a
  run is its record, not the possibility of producing it again. This is the difference between a
  language model and the generator of `aco-draw`, whose seed reproduces its draws.
- **The request is named by its digest.** Every answer carries the SHA-256 of the request (model,
  messages, temperature, max_tokens) and the model that answered. The API key is read from the
  environment and is never part of an answer.
- **A transcript makes a run repeatable without a model.** `answers.jsonl` holds four answers for
  this request with no model named (`LLM_MODEL` unset). They are stand-ins written by hand for the
  tests, labelled as such in every recorded answer, not answers of a language model: one feasible
  tour of length 156, one tour that breaks the precedence, one answer with no tour, and the optimal
  tour. With a model named, the request and its digest change, the transcript does not apply, and
  the model is called; `LLM_CACHE` (or `"cache"`) keeps its answers for a later re-execution.

## 5. Plan

Phases 1 and 2; phase 3 until terminal; one KPI step.

To ask a model, set the endpoint and the model, and optionally a key and a cache:

```bash
export LLM_BASE_URL=http://localhost:11434/v1    # e.g. Ollama; or https://api.openai.com/v1
export LLM_MODEL=llama3.1:8b                     # the exact name the provider gives
export LLM_API_KEY=...                           # if the provider needs one
export LLM_CACHE=answers-live.jsonl              # optional: keep the answers
python -m ztes run examples/llm-tour
```

## 6. Expected end

With the transcript (no model named): 20 events. `ask`, `check` and `best` end in permanent wait.
Four answers, four verdicts (feasible 156; infeasible; no tour; feasible 100), and under the agenda
two bests, 156 and then 100, the optimum. Under any schedule the last best has length 100.

With a model, the number of answers is CALLS; everything else depends on what it answers.

## 7. Files

`system.json` (abstractions, the source with its request, types, constants, plan, expect),
`lib.py` (`parse_walk`, `evaluate`), `answers.jsonl` (the stand-in transcript), and the
specifications of `ask`, `check` and `best` in `abstractions/`.

## 8. Execution indicators (KPI)

The profile of each abstraction: invoked, admitted, Not Yet, false. With the transcript, `ask` is
invoked five times and admitted four: after CALLS answers the source gives no occurrence, and its
fifth invocation is Not Yet.
