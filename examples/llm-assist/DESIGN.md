# llm-assist: a language model where the search of ZTES is stuck (design and pilot)

*Paper: §5.2, S1.4 and R2. A pilot between `llm-tour` and `llm-organize`; the study that followed is
in [`llm-organize`](../llm-organize/DESIGN.md).*

**What this example adds.** ZTES builds a tour and improves it by local search; only when no move
improves the best tour does it ask a language model, and only for part of the work. Every proposal
is judged by the criterion; the record keeps what was asked, why and what came of it.

## 1. Abstractions

| Abstraction | [ω] candidate | [τ] criterion |
|---|---|---|
| `start` | the greedy tour | feasible, recomputed |
| `improve` | the best improving move from the best tour; ⊥ at a local optimum | a neighbour, feasible, shorter |
| `ask` | external boundary (`llm`): when the best tour is a local optimum, a request whose form depends on the arm | the next call, given without an error |
| `check` | the tour the answer gives, spliced into the best tour where the arm says, and its verdict | recomputed from the recorded answer |
| `best` | the shortest feasible tour | recomputed, shorter than the best |

Arms (constant ARM): **Z** ZTES alone; **ZS** the model reorders a segment of consecutive cities;
**ZR** the model puts back cities taken out of the best tour; **ZW** the model is given the whole
instance and the stuck tour; **L** the model alone, as in `llm-tour`.

## 2. Pilot (6 December 2026, 20 cities, optimum 979 proved by HiGHS)

| Arm | Model | Calls | Tokens | Final |
|---|---|---|---|---|
| Z | — | 0 | 0 | 1036 (+5.8 %) |
| ZS (segments of 8) | gpt-5.5, low | 8 | 31,380 | 1036 |
| ZS (segments of 8) | gpt-6.2-astra, low | 8 | 12,434 | 1036 |
| ZW | gpt-6.2-astra, low | 4 | 14,133 | 979 |
| L | gpt-6.2-astra, low | 6 | 13,461 | 979 |

ZW: ZTES 1036, the model 1007 and 988, ZTES local search 979, the optimum. ZS could not succeed: no
segment of 8 or 10 consecutive cities of the tour 1036 can be reordered to a shorter tour (checked
by enumeration), so the gap was global and the decomposition, not the model, was wrong. Every record
replays without the service.

## 3. What followed

The pilot showed that what the model is asked matters more than which model: a segment chosen by
position is the wrong question, and the model's own view of where the tour is wrong looked like the
useful one. `llm-organize` therefore separated the look at the instance (`frame`) from the diagnosis
at a stall (`diagnose`), let ZTES do the repair, and measured the diagnosis against random sets. That
measurement showed that the model does not know where the tour is wrong, and that the repair of
ZTES carries the solution (see its §5).
