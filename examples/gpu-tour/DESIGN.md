# NVIDIA cuOpt on a GPU as an external service: design (step 0, a probe)

*The GPU rung of the ladder of proposers (local repair of ZTES, a GPU solver, a language model, a
quantum processor), each an external service whose answers the criterion judges and replay reads
without the service. Here only the probe: what cuOpt proposes for the instances of the LLM study.*

**What was run.** `probe.py` sends the twenty instances of the series of `llm-repair` (OEE Heuristic
Agents: tours with time windows and four precedence pairs, 30 cities, optima proved by HiGHS) in one
call to `modal_app.py` on a Modal T4 (NVIDIA cuOpt 26.10, 10 s of solver time per instance). Every
returned tour is judged again by the criterion of `llm-tour` (every city once, the pairs, the
windows) and compared with the proved optimum and with the local search of ZTES alone.

**Encoding.** cuOpt accepts pickup and delivery pairs only when every order is in a pair. A
precedence pair [p, q] is a pickup at p and a delivery at q; every other city c is a pickup and a
delivery both at c, at cost 0 between them; two visits of a city in a row are one visit.

**Results (7 December 2026, `results/`).**

| Probe | Feasible after the check | At the proved optimum |
|---|---|---|
| precedence left out (`probe-2-without-pairs.json`) | 8 of 20 | 8 (the other 12 tours, shorter than the optimum, break a pair and were refused) |
| precedence as pairs (`probe-3-pairs.json`) | 18 of 20 | 18 |

In two instances of the second probe cuOpt visited one city twice, not in a row (pickup and delivery
of the same city apart), at a length below the optimum; the check refused both. On the same twenty
instances the local search of ZTES alone stops 2 to 9 % above the optimum by construction of the
series; in the LLM study the best arm with a model reached the optimum in 22 of 40 runs and random
sets in 27 of 40.

**A standard benchmark (7 December 2026, `results/bench-n100.json`).** `bench.py` runs the same
function on every instance of 100 customers of the TSPTW benchmark compiled by López-Ibáñez and
Blum: Dumas et al. (1995), windows of width 20, 40 and 60, and the extended set of Gendreau et al.,
widths 80 to 160, five instances each, 20 s of solver time per instance, judged again against
every window and compared with the best-known travel times:

| Set and width | Feasible | At the best known | Largest gap |
|---|---|---|---|
| Dumas, 20 / 40 / 60 | 15 of 15 | 15 | 0 % |
| Gendreau, 80 / 100 / 140 | 15 of 15 | 15 | 0 % |
| Gendreau, 120 | 5 of 5 | 4 | 0.32 % |
| Gendreau, 160 | 5 of 5 | 3 | 0.75 % |

37 of 40 at the best-known value, none below it, a mean gap of 0.03 %; all 40 jobs in one call of
about 14 minutes on one T4.

**150 and 200 customers (Dumas, `results/bench-n150-n200.json`, 30 s per instance).** All 25 feasible,
23 at the best-known value, none below it; the two others 0.12 % and 0.10 % above.

**Next.** cuOpt as a rung of ZTES: an adapter that calls the function, its tour admitted as an
occurrence and judged, a tour refused for a double visit handed to the repair of ZTES; and the
ladder, in which a rung is asked only when the cheaper ones below it have stalled.
