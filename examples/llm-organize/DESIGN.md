# llm-organize: a language model as abstractions of ZTES (design and results)

*Paper: §5.2 (boundary abstractions), S1.4 and R2; external services in
[docs/external-services.md](../../docs/external-services.md). Tags: [C] epistemic, [ω] ontological,
[τ] eschatological (see the README of the examples). The study run with this example (192 runs,
December 2026) is in OEE Heuristic Agents, `examples/llm-repair`, and in Section 6.6 of the paper
"Observable, Governable, Cooperative".*

**What this example adds.** In `llm-tour` the model is asked for whole tours. Here it is asked only
for what ZTES cannot compute from the record: a deep look at the instance once (`frame`), and, at
every stall of the local search, a diagnosis of which cities to take out (`diagnose`). ZTES builds,
improves, repairs, judges and remembers. Horizons decide when the model is asked; nothing schedules
it. A control, `random_sets.py`, answers every request with random sets through the same machinery, so
that what the model adds can be measured.

## 1. Problem

A tour from city 0 with an asymmetric matrix D, a time window [A[j], B[j]] at every city (waiting
allowed; a late city makes the tour infeasible), the return to city 0 by B[0], and precedence pairs
[p, q] (p before q). Instances of 20, 30 and 40 cities (`instances/`, each with the seed and parameters of its generator in
`gen`; the generator is `examples/llm-repair/generator.py` of OEE Heuristic Agents), with optima proved
by HiGHS; the
series of twenty instances of the study is in OEE Heuristic Agents.
The optimum is read by `live.py` and the analysis of the study only, never by a specification. Local search alone
(greedy construction, then moves of 1–3 consecutive cities and reversals) stops 2–9 % above it.

## 2. Lifting: the abstractions

| Abstraction | [ω] candidate | [τ] criterion |
|---|---|---|
| `frame` | external boundary (`llm`): once, if FRAME is set, an order of the cities after a deep look at the instance | the first call, given without an error |
| `framed` | the order the answer writes, and whether it is an order of all cities from city 0 | recomputed from the recorded answer |
| `start` | the tour built from the order (`guided`), or greedily (`construct`) | feasible, recomputed |
| `improve` | the best improving move from the shortest tour known; ⊥ at a local optimum | a neighbour, feasible, shorter, recomputed |
| `stall` | the best tour when no move improves it, once per tour | recomputed |
| `diagnose` | external boundary (`llm`): if DIAGNOSE is set, while the best tour is the last stall and fewer than STALL repairs in a row failed, the stuck tour with start, latest start and wait at each city, the sets already tried at this tour, and (MODES) where to look first; at most CALLS calls | the next call, given without an error |
| `repair` | the last K sets the answer names (each 1 to R cities, not city 0), those not tried at this tour taken out and put back (`reinsert`, three orders, local search); the shortest result | recomputed from the recorded answer and the memo |
| `best` | the shortest feasible tour among the start, the last move and the repairs | recomputed, shorter than the best |

The rules and the whole instance form one static prefix of every request (the system message,
sent to OpenAI as a developer message with a cache key); the task comes last. Providers serve the
prefix from their cache: 63–91 % of the input tokens in the runs with gpt-6.2-astra, 82–99 % with DeepSeek.

## 3. Arms

| Arm | What changes |
|---|---|
| Z | no model: local search only |
| F, Fm | a deep look once (high or medium reasoning), then ZTES |
| D, D3 | a diagnosis at every stall (STALL 2 or 3), one set per answer |
| FD, FD3 | both (FD3 also R = 12) |
| D6n | many quick diagnoses without reasoning: STALL 6, CALLS 30 |
| D6v | D6n with K = 6 sets per answer, written as a distribution with a probability each; STALL 4 |
| D6vm | D6v, each diagnosis told a different principle to look at first (long legs, waiting cities, cities without slack, precedence pairs, first or second half) |
| R6 | the control: D6v with `random_sets.py` in place of a model (half random cities, half a random stretch, 3 to R cities each), no tokens |

Models: gpt-6.2-astra (OpenAI), deepseek-v4-pro and deepseek-v4-flash (DeepSeek).

## 4. What the study found

In short (the tables, the probes and the analysis are in `examples/llm-repair` of OEE Heuristic
Agents): at 30–40 cities the repair of ZTES carries the solution, and random sets through the same
machinery (R6) reach the proved optimum as often as any model, more often than DeepSeek on a series
of twenty instances (27/40 against 22/40); asked at the same stuck tour, no model proposes cities that
are out of place more often than random sets do; without the memo 67 % of the sets a model proposed
repeated, with it 4–17 %; reasoning is what costs, and many parallel calls without reasoning cost
almost nothing. What the record adds (the memo, the control, replay without the service) is what this
example shows.

## 5. Running

- `live.py ARM --keys FILE --out DIR [--instance FILE] [--provider P]`: one run (keys never written).
- `batch.py JOBS --keys FILE --root DIR`: many runs side by side; continued from the records.
- the probe and the analysis of the study: OEE Heuristic Agents, `examples/llm-repair`.
- With the stand-in of `llm-tour` (tests), the pinned record has 48 events; `tests/test_llm_organize.py`
  checks the repair, the memo and the control.

## 6. Files

```
system.json            abstractions, types, constants (FRAME, DIAGNOSE, CALLS, STALL, R, K, MODES, efforts, prompts, instance)
lib.py                 evaluate, construct, guided, improving, descend, reinsert, requests and verdicts, memo
abstractions/          the eight abstractions of §2
instances/             n20-s1, n30-s6, n30-s13, n40-s2
live.py, batch.py      runs with a provider
random_sets.py         the control endpoint
```
