# NVIDIA cuOpt on a GPU as an external service: design

*Paper: §5.2 (boundary abstractions), S1.4 and R2. The GPU rung of the ladder of proposers (local
repair of ZTES, a GPU solver, a language model, a quantum processor), each an external service whose
answers the criterion judges and replay reads without the service.*

## The system

| Abstraction | [ω] candidate | [τ] criterion |
|---|---|---|
| `solve` | external boundary (service `gpu`): the tours of one call for INSTANCE, one per numbering in PERMS, all at once, TIME_LIMIT seconds each | the one call, without an error, one result per numbering |
| `check` | every tour judged: every city once, every pair, every window, back at city 0 in time; the shortest feasible | the verdict recomputed from the recorded tours |
| `best` | the shortest feasible tour proposed | it keeps every window and pair, it was proposed, no feasible proposal is shorter |

The adapter `gpu` (`ztes/external/gpu.py`) runs NVIDIA cuOpt through Modal when `ZTES_GPU=modal`
(the app is `modal_app.py`, the credentials come from the environment and never enter the record);
otherwise it is a stand-in on the CPU, an exact enumeration for at most nine cities, labelled as such
in the provenance. The pinned record uses the stand-in on the eight-city instance of `llm-tour`: 13
events, the optimum 158 from every numbering. `live.py` runs the system on a GPU for an instance of
the series of `llm-repair` or of the TSPTW benchmark, with the call below, and replays the record
without the GPU.

**The first runs on a GPU (7 December 2026, `results/ztes-runs.records.json.gz`).** With `live.py`
on a Modal T4:

| Instance | Call | Tours (lengths, all feasible) | Admitted | Reference | On the clock |
|---|---|---|---|---|---|
| n30-s101 (LLM series, four pairs) | 4 numberings × 2 s | 1243, 1243, 1242, 1242 | 1242 | 1242, proved optimum | 72 s (a cold start) |
| Dumas n200w40.003 | 6 numberings × 5 s | 943, 934, 937, 936, 937, 933 | 933 | 933, best known | 25 s |

Both records (13 events each) replay without the GPU. The original numbering alone would have
missed both references; the best of the numberings, chosen by the criterion, reached both.

## The probes that fixed the call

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

**How much time, and what parallel calls give (`results/portfolio-1.json`).** 25 instances (all of
200 customers and n150w60 of Dumas, n100w120 and n100w160 of Gendreau), time limits 1, 2, 5 and
10 s, six numberings of the cities each (the original and five shuffled), 24 calls in parallel, 600
runs, every tour judged again:

| Limit | One run (original numbering): at the best known | mean gap | Best of six: at the best known | mean gap |
|---|---|---|---|---|
| 1 s | 1 of 25 | 3.99 % | 2 of 25 | 1.62 % |
| 2 s | 6 of 25 | 2.62 % | 8 of 25 | 0.85 % |
| 5 s | 13 of 25 | 0.29 % | 22 of 25 | 0.017 % |
| 10 s | 17 of 25 | 0.11 % | 23 of 25 | 0.009 % |

All 600 tours but one (1 s) were feasible. cuOpt runs to the limit it is given; at 1 to 2 s the
tours of 150 to 200 customers are 1 to 4 % above the best known, at 5 s within a few tenths. Six
renumbered calls of 5 s in parallel (the same 5 s on the clock, 30 GPU-seconds) beat one call of
10 s (22 against 17 instances at the best known), and in the earlier single runs of 20 to 30 s 20 of
these 25 were at the best known. The renumbered runs differ enough to be worth combining, and
the criterion of ZTES picks the best of them. cuOpt's curve of best results (`dump_best_results`)
came back empty in this version; the load time of cuOpt in a warm container was under 3 s.

**The call for the example.** A time limit of about n/40 s (5 s for 200 customers, never under
2 s), four to six renumbered calls in parallel (Modal's Starter plan runs ten GPUs at once), as many
instances per call as fit, and every tour judged by the criterion before it is admitted.

**Next.** A tour refused for a double visit handed to the repair of ZTES; and the ladder, in which a
rung is asked only when the cheaper ones below it have stalled.

## TSPLIB: plain tours of 200 to 13509 cities

The question: how close to the optimum does cuOpt come on the symmetric instances of TSPLIB as they
grow, at about n/40 s and n/10 s per call, alone and as the best of four renumbered calls? No time
windows here: one vehicle, every other city an order. The ladder (`tsplib.LADDER`): kroA200, pr439,
rat783, pr1002, u1817, pcb3038, fnl4461, rl5915, and usa13509 on request; all EUC_2D, all solved to
optimality (optima of the larger ones as in the DIMACS TSP Challenge table, of all of them as in the
TSPLIB list of best solutions).

**The data and the metric.** The library tsplib95 is not used (`tsplib.py` says why). Coordinates
are read as real numbers, the metric is TSPLIB's nint in float64, and it is computed on two code
paths: `tsplib.matrix` (numpy by blocks, in the Modal container, so the caller sends coordinates,
not a matrix of up to 182 million entries) and `tsplib.length` (edge by edge, the judge on the
caller's side). Checked before any GPU call, on two GitHub copies of TSPLIB that agree byte for byte
on every file of the ladder:

* the full matrix of kroA200, pr439, rat783, u1817 and d2103 (the last two with real coordinates)
  equals the one of tsplib95 0.7.1 in every entry, taken through `get_nodes()`; the judge equals the
  matrix on a random tour of each; tsplib95 needed 7.8 s for d2103 (about five minutes for usa13509),
  `tsplib.matrix` 4.3 s for usa13509;
* the judge gives TSPLIB's optimum exactly on its optimal tours of pcb442 (50778), pr1002 (259045) and
  pr2392 (378032); `tsplib_bench.py` repeats this check and the SHA-256 of every file before each run;
* every entry of the ladder is below 2²⁴ (largest 575461, in usa13509), so float32 holds the matrix
  exactly.

**The call.** `modal_app.solve_coords(name, xy, kind, limits, perm)`: the cities renumbered by perm
(city 0 kept), the matrix built, one solve per time limit; the GPU's memory in use is reported after
each. One call per instance and numbering, the largest first, ten at once.

**First run (T4, four numberings, n/40 s and n/10 s).** Up to 1817 cities cuOpt is close to the optimum:
kroA200 at it in 5 s, pr439 at it as the best of four in 44 s, pr1002 0.36 % and u1817 0.98 % above
it as the best of four at n/10 s (one numbering: 0.72 % and 1.42 %). From pcb3038 on, every tour is
practically random (37 to 74 times the optimum), whatever the limit: cuOpt reports status 0 and an
objective equal to the judged length, so the metric is the same on both sides (64 of 64 tours), and
the tour is simply not improved. All 64 tours were permutations. Archived in
`results/tsplib-1.json` and `.txt`, the tours in `results/tsplib-1.raw.jsonl.gz` (all 64 judged again: same lengths).

**The question it leaves.** The improvement phase of cuOpt keeps route data in shared memory while
it searches for moves (NVIDIA's description of the algorithm); a TSP is one route of n cities. If the
route of 3000 cities does not fit the shared memory of a T4, the search would not run and only the
initial solution would come back. `tsplib_diag.py` looks for the threshold on a T4 (prefixes of
pcb3038, against the nearest-neighbour tour) and asks the same instances on an L4 and an A100.

**Diagnosis (`results/tsplib-diag-1.*`, all 9 tours judged again).** On a T4 the first 2000 and 2200
cities of pcb3038 are solved well in 60 s (17 % below the nearest-neighbour tour); from 2400 cities
the tour is random (27 times the nearest-neighbour tour). The threshold moves with the GPU: pcb3038
(3038 cities) comes out 5.88 % above the optimum on an L4 and 4.03 % on an A100 in 76 s, while rl5915
stays random on both. The threshold grows with the shared memory a block may use (64 KB on a T4,
99 KB on an L4, 163 KB on an A100): about 28 bytes per city of the route would put it near 2300,
3500 and 5800 cities, consistent with all thirteen observations. This is a consistent explanation,
not a confirmed one: cuOpt's sources were not read.

**Consequence for the call.** One cuOpt route holds at most about 2200 cities on a T4 (about 3500 on
an L4, 5800 on an A100); a larger tour has to be assembled from parts below that size.

**Tours from parts (`decompose.py`, `tsplib_split.py`, `modal_app.solve_part`).** The cities are split
by recursive median bisection into k balanced parts, the parts ordered by the shortest tour of their
centroids, and between consecutive parts the closest pair of cities chosen as a seam (the exit of one,
the entry of the next; never the same city for a part's entry and exit). Each part goes to its own T4
as an open path (one vehicle, start at the entry, end at the exit); a path is admitted only if it runs
from the entry to the exit through every city of the part once, and the joined tour is judged whole.
The first test is pr1002 in 2 and 4 parts, where the loss of the seams can be read against the
optimum and the whole-tour runs.

**pr1002 from parts (`results/split-pr1002-1.*`, tours rebuilt from the paths and judged again).**
All 24 open paths were admitted: cuOpt keeps the given entry and exit, and its objective equals the
judged length of the path. In 2 parts the tour is 1.33 % above the optimum at 25 s (numbering 0;
the whole tour in one call: 1.76 %) and 0.94 % at 100 s as the best of two (whole: 0.72 % for one
call, 0.36 % for the best of four). In 4 parts of about 250 cities it is 2.08 % at both limits: the
paths no longer improve, so what is left is the price of the decomposition (every part visited in
one stretch, between fixed seams), not of the seam edges, which add only 621. The price falls as the
parts grow relative to their border; for usa13509 in 8 parts of about 1690 cities it should be
smaller than here, and the paths themselves are expected near 1-1.5 % (u1817 as a whole: 1.42 % at
182 s).

**usa13509 from 8 parts (`results/split-usa-1.*`, tours rebuilt and judged again).** All 32 open
paths admitted. The joined tour is 4.57 % above the optimum at 45 s per part (one numbering), 2.90 %
at 170 s, 2.81 % as the best of two at 170 s (20544648 against 19982859); the seam edges add 96367,
0.48 % of the optimum. The paths still improved by about 1.6 % between 45 and 170 s, so neither the
parts nor the price of the decomposition is settled yet. Sixteen calls of about 3.6 minutes each on
T4s, ten at a time: a tour of 13509 cities from a solver whose single route stops near 2200 on that
GPU.

**Rounds of windows (`tsplib_windows.py`).** From the tour of parts (`results/usa13509-round0.json`,
the best of two at 170 s), the tour is cut into 8 stretches of consecutive cities; each goes to its
own T4 as an open path between its own first and last city and is kept only if the path is shorter
(same ends, same cities once), so the tour can only improve and changes by exactly the gains, which
the judge checks after every round. Round 1 shifts the stretches by half a part, so each window
straddles one seam of the parts; round 2 takes the parts' own stretches again.

**Two rounds on usa13509 (`results/windows-usa-1.*`; both rounds replayed from the recorded paths
give the recorded tours exactly).** Round 1 (windows across the seams) kept 5 of 8 windows and gained
82037: 2.81 % -> 2.40 %. Round 2 (the parts' own stretches) kept 5 of 8 and gained 34199: 2.23 %
above the optimum (20428412 against 19982859). Every one of the 32 paths was admitted, but 13 were
longer than the stretch they were to replace: cuOpt starts each window from nothing, so 200 s on
1690 cities does not always reach a path that an earlier call already found. That is the limit of
this loop as built: without a warm start a window can only win where the earlier path was weak.

**What the example shows.** A GPU solver whose single route stops near 2200 cities on a T4 gives a
tour of 13509 cities 2.23 % above the optimum when ZTES splits the work below the threshold, runs the
parts in parallel and keeps only what the judge admits as shorter: 8 + 32 + 32 calls in all, every
tour and path re-judged, every round reproducible from the record.
