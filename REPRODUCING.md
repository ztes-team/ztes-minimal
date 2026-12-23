# Reproducing the results of the papers

This page lists every result of the base paper that comes from this repository. For each it gives
the command that produces it, what the command prints, and the test that checks it. Section, table
and theorem numbers refer to version 7 of the base paper, *A Calculus of Execution for Interacting
Binary Relations* (Zenodo 2026, https://doi.org/10.5281/zenodo.25579819).
For the companion preprint [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588),
see the reproduction instructions in
[oee-heuristic-agents](https://github.com/ztes-team/oee-heuristic-agents/blob/main/REPRODUCING.md).

For the heuristic laboratories, use the revision `db8926cf` pinned by OEE Heuristic
Agents. That revision and the archived tag `v0.1.4` report `0.1.3` in `pyproject.toml`.
Use the Git revision to identify the experimental code. The packaging label on the
current branch agrees with the citation metadata. The four SAT witness records
require the separate `v0.1.2` environment described in OEE Heuristic Agents.

```bash
pip install -r requirements.txt          # Python 3.12 or later
python -m pytest -q                      # every check below, in about ten minutes
python -m pytest -q -m "not slow"        # a fast subset without the repeated runs by workers, about a minute
```

Every `run` ends with `R2  replay of N events: OK` (the whole record replayed from the empty prefix)
and `Expect  OK` (the end stated in `system.json` holds). Under the agenda every record is the same
on every machine; `tests/test_records.py` pins each one by its number of events and a digest.

## What the executions confirm, and what they do not

The theorems are proved in the paper. The executions confirm, on these instances, four things:
the construction is realizable, every judgment replays from the empty prefix, a violated
safeguard is detected, and results determined by their inputs do not depend on the schedule. They
make no claim of speed. Where an execution shows an infinite object, it shows a finite prefix of it.

## The examples of Section 8 and Table 8

| Paper | Command | What it prints | Test |
|---|---|---|---|
| §8.2, Table 6: dyadic intervals for √2 | `python -m ztes run examples/dedekind-cut` | the intervals [1, 2], [1, 3/2], [5/4, 3/2], [11/8, 3/2], [11/8, 23/16]; 26 events | `test_example_meets_its_expected_end` |
| §8.2 (simplified): bisection for √2 | `python -m ztes run examples/sqrt2` | bounds 3/2, 5/4, 11/8, 23/16, 45/32, 91/64; `lower` closed on 181/128, `upper` in permanent wait; 16 events | `test_sqrt2_termination_states` |
| §8.3: prime witnesses | `python -m ztes run examples/prime-witnesses` | under the agenda 10 = 5 + 5, 14 = 7 + 7, 20 = 3 + 17; twins (3, 5), (5, 7), (11, 13), (17, 19); 26 events | `test_example_meets_its_expected_end` |
| §8.3: 3 + 7 in another execution | `python -m ztes run examples/prime-witnesses --workers` | under some schedules 10 = 3 + 7, because 7 is already recorded when `goldbach` is invoked (`docs/distribution.md`) | `test_every_example_under_random_schedules` |
| §8.4: the interface defect | `python -m ztes run examples/dedekind-cut` | after the first execution: `intervals permanent wait (Not Yet): waits on external ['bound']` and the diagnosis | `test_dedekind_cut_repair` |
| §8.5: governed horizon repair, R2 across it | the same run | ontology v2 of `intervals` is recorded before the first interval; R2 replays every event, those before the repair under v1 | `test_dedekind_cut_repair` |
| §8.7, Table 7: factorization by reused certificates | `python -m ztes run examples/factorization` | h₁ = 2·3·5·7·11, h₂ = h₁·13, h₃ = h₂·17, h₄ = 17·19·23; 27 events | `test_factor_criterion_rejects_a_false_certificate` |
| §8.8: Held–Karp over three questions | `python -m ztes run examples/tsp --metrics` | 192, 256 and 0 new subproblems; `"subproblems": 448, "needed": 720`; 468 events | `test_tsp_is_optimal_and_reuses_recorded_subproblems` |
| §8.8: the 230 evaluations of `tour` | the same run | `tour  230  3  227  224  0`: 230 invocations, 3 admitted, 227 Pending, of which 224 stop before the body runs, no false judgment | `test_tsp_kpi_measures_reuse_on_demand` |
| §8.8: branch and bound | `python -m ztes run examples/tsp-bnb --metrics` | 34 expansions of 1,237 internal nodes for seven cities, 14 of 8,660 for eight (16 without the seed); length 38; 71 events | `test_tsp_bnb_prunes_by_recorded_bounds` |
| §8.8: Ant System with a quota | `python -m ztes run examples/aco --metrics` | 60 tours, best 52 against the optimum 50; 73 events | `test_aco_tours_are_valid_and_measured_against_the_exact_optimum` |
| §8.8: Ant System with recorded draws | `python -m ztes run examples/aco-draw --metrics` | 60 admitted draws, best 54 with seed 1; 138 events | `test_aco_draws_are_recorded_and_replay_never_asks_the_source` |
| §1.1, Table 2: two payments, equal payloads | `python -m ztes run examples/payment` then `python -m ztes explain DIR N` | transfers 1 and 2 have equal payloads and different grounds; the third is refused; 21 events | `test_payment_grounds_are_in_the_evidence` |
| §9.2 (Definition 14), §9.3: ethics, ecology and energy as criteria of their own | `python -m ztes run examples/agent` | T1–T4 executed; T5 refused (an objection), T6 (the drought budget, 70 > 60 m³), T7 (no answer before the deadline); 15 m³ compensated for T3; 85 events | `test_agent_decides_on_three_recorded_verdicts` |

`--record DIR` keeps the record; `python -m ztes explain DIR N` shows the ground of event N, and
`python -m ztes verify DIR` replays a kept record. Positions are numbered from zero here and from one
in the paper (§4.1.2): position k in the output is position k + 1 in the paper.

Stop writers before verifying an archive. The CLI checks all event keys for gaps on disk or
in Redis (which requires `SCAN`), skips worker notes, and rejects missing or empty records.
The in-memory replay API still accepts the empty mathematical prefix. Both replay modes run
their checks under `python -O` as well.

On a trusted copy, record the count and the final event's SHA-256 printed by `verify`.
Publish them separately. On a second copy, use
`python -m ztes verify DIR --expect-count N --expect-tip HASH` with those values.
Either option detects a missing suffix. A count alone cannot distinguish two histories of
equal length. Without an independent reference, a valid shorter prefix can pass replay.

## The examples of §5.4, §6.5, §8.3, §8.7 and §9.3

These results come from the models under `examples/computability/` and `examples/physics/`. The
drivers verify archived records; `ztes run` executes the ordinary systems from genesis.

| Paper | Command | What it prints | Test |
|---|---|---|---|
| §5.4: eight targets reuse one settlement graph | `python examples/computability/structural-memoization/experiment.py --verify examples/computability/structural-memoization/results/records.json.gz` | 13 archived records, each `full replay OK`, among them `series_cold_8` (110 events) and `series_warm_8` (111); the README of the model gives the complete plans tested, 4, 16 and 32 for one, four and eight targets without publication and 0 with it | `test_published_executions_replay_and_can_be_reproduced` |
| §5.4: the work of a derivation and of a reuse | `python -m ztes run examples/computability/structural-memoization/thread/scaling --record DIR`, then `python -m ztes explain DIR 88`; the same for `thread/scaling-pruned` | the `kpi` payload: `tested` 4, 15, 64 and 325 for k = 2 … 5 under the blind planner and 3, 6, 10 and 15 under the pruning planner, 0 for every reuse; 89 events each | `test_the_work_of_a_fresh_derivation_is_that_of_the_planner_version`, `test_a_reused_plan_costs_one_proof_in_the_ontology_and_one_in_the_criterion` |
| §6.5: a certificate of unreachability and a compensation | `python -m ztes run examples/physics/absorbing-walk/dark`, then `python -m ztes run examples/physics/absorbing-walk/dephasing` | `dark`: the certificate `{"pair": [2, 3], "dark": "1/2", "bound": "1/2", "k": 2}` and absorption below 1/2 at slice 40; 53 events. `dephasing`: the compensation after slice 20 with q = 1/4, and `goals` [22, 30, …], the first slice of each threshold 1 − 2⁻ᵏ, so 3/4 is first reached at slice 30; 76 events | `test_dark_keeps_half_of_the_walk_from_the_trap_at_every_slice`, `test_the_compensation_is_admissible_only_after_a_certificate`, `test_dephasing_restores_reachability_after_the_governed_change` |
| §8.3: a governed count of ordered prime pairs | `python examples/computability/goldbach-governed-convolution/experiment.py --verify examples/computability/goldbach-governed-convolution/results/records.json.gz` | for 20, 4 ordered pairs, and 3 after the change in `governed_reuse` and `governed_fresh`; 1 forward transform for the second query with reuse and 2 without; 28, 31, 32 and 28 events replayed | `test_all_archived_goldbach_runs_regenerate`, `test_tampered_successor_evidence_is_refused_at_its_own_event` |
| §8.7: a governed change of search control | `python examples/computability/factorization-patterns/experiment.py --verify examples/computability/factorization-patterns/results/records.json.gz`, then `python examples/computability/factorization-patterns/population.py --check` | 10 search probes under `parity` and 8 under `fresh` and `reuse` (2,929 in four square tests instead of six); `All 4 injected faults were rejected`; over 153 targets, 338 square tests under `parity` and 325 with the mask, 16 compatible targets | `test_native_fixture_regenerates_published_records`, `test_probe_criterion_rejects_omitting_a_failed_target_probe` |
| §9.3: a certificate, a decision, a governed change, refunds and closure | `python -m ztes run examples/computability/structural-memoization/thread/governed` | the certificate of X (`"bound": 100, "loss": 110`), the decision of `review-board`, the mandate with the rules r2, X settled with draws [60, 40, 10], and the closure of X after the refunds of the buyer and the carrier; 118 events | `test_the_rules_change_once_and_the_certified_case_is_paid_in_full_under_the_new_rules`, `test_a_pattern_of_the_earlier_rules_crosses_the_change_only_by_a_new_proof`, `test_closure_needs_a_refund_for_every_affected_party` |

## The eight safeguards (Table 5, Theorems C, C′ and D)

```bash
python -m ztes defects
```

runs the ant colony on a sound mechanism (73 events, replay OK) and on eight defective ones. The
full replay stops every defective record. The replay of judgments (`verify --judgments`) stops
seven; it misses case 3, whose draws were never recorded. There every stored tour still passes its
criterion, so R2 holds, and what fails is single-valuedness of the realization (S1.2), which only
the full replay checks (§8.8).

| | Safeguard | Full replay stops at | Lost |
|---|---|---|---|
| 1 | append-only (S1.1) | event 9 of 19: the realization no longer matches the record | R2 |
| 2 | shared order (S1.1) | event 20 of 21: criterion version not active | R1 |
| 3 | recorded inputs (S1.2) | event 7 of 20: the realization is ⊥, the record has a tour | S1.2 |
| 4 | immutable versions (S1.3) | event 3 of 19: specification address | R2 |
| 5 | endogenous activation (S1.3) | event 19 of 20: ontology version not active | R1 |
| 6 | retained evidence (S1.4) | event 5 of 19: the realization no longer matches the record | R2 |
| 7 | certification (S1.5) | event 67 of 68: criterion is false on replay | R2 |
| 8 | record, then activate | event 19 of 21: criterion version not active | R1 |

Tests: `test_each_of_the_eight_deviations_is_found_by_replay`,
`test_the_faster_mode_finds_every_defect_but_the_hidden_draw`.

## Schedules and failures (Theorem K, Corollary 7)

```bash
python -m ztes run examples/factorization --workers     # one worker per abstraction
python -m pytest -q tests/test_workers.py               # random schedules and killed workers
```

Under every schedule tested, every record replays and every abstraction ends in the same state. A result
determined by its inputs has the same history of every lineage as under the agenda; a result
resolved against the context it finds (D1) may take another valid course. All ten examples were
run under 40 random schedules each (400 runs) without a replay failure, and the nine of 0.1.0 also
with workers killed and started again; `docs/distribution.md` gives the details and the limits.

## The contributions of Table 10

| Contribution | Confirmed here by |
|---|---|
| C1 Two interacting relations | `prime-witnesses` (the record resolves 10), `factorization` (certificates checked without search), `payment` (equal payloads, different grounds), `agent` (one proposal, three criteria of its own: ethics, ecology, energy) |
| C2 Inseparable substrate | R2 for every example; `python -m ztes defects`; governed changes in `sqrt2`, `dedekind-cut` and `tsp`; experiment E2: R2 holds even where the history depends on the schedule, which only Principle R excludes |
| C3 Taxonomy of execution outcomes | `sqrt2` (a finite prefix of the unbounded bisection, class 𝔒), `dedekind-cut` (class 𝔓 and its governed repair); experiment E7: what a finite record shows, 𝔗 and 𝔓 from terminal records (𝔓 also in E4) |
| C4 Nondeterminism in the record | `tests/test_workers.py`: the same histories under random schedules; experiment E6: the same verdict in every tested schedule while the abandoned work varies (Corollary 7) |
| C5 Agnosticism | one Z₀ for all ten examples, with no code specific to any of them; `tests/test_config.py`: the same record in memory, on disk, on Redis, in process and over HTTP |
| C6 Reuse and pruning | `tsp` (448 of 720 subproblems), `tsp-bnb` (34 of 1,237 and 14 of 8,660 nodes), the 224 of 227 Pending evaluations of `tour` that stop before the body runs; experiments E3 (each value once, a new root continues the record) and E4 (only demanded arguments: 242 values for f(10⁹)) |

The remaining rows of Table 10 (learned clauses, the adaptive agent, k-SAT) come from
oee-heuristic-agents.

[`docs/glossary.md`](docs/glossary.md) gives the terms of the paper next to those of the output,
in particular Pending in the paper and Not Yet in the output.

## Experiments (§8.9)

[`experiments/README.md`](experiments/README.md) describes seven experiments on control as
interacting relations. Each is run by one command and checked by `tests/test_experiments.py`.

| Experiment | Command | What it prints |
|---|---|---|
| E1 a loop without a loop | `python experiments/run.py e1` | 111 steps, 232 events, the exit on guard(111) = false |
| E2 the end is recorded | `python experiments/run.py e2` | sum 39 in normal form; the control gives 5 under the agenda and by workers a sum that can change with the schedule (for example 16, 17 or 39), and R2 passes for every run |
| E3 the record is the memo and the stack | `python experiments/run.py e3` | A(3, 4): 315 values against 10 307 naive calls; A(3, 5) adds 321; A(3, 7) = 1021 at depth 1023 |
| E4 only what is demanded; a cycle | `python experiments/run.py e4` | f(10⁹) from 242 values; the cycle ends quiescent after 9 events |
| E5 self-similarity | `python experiments/run.py e5` | nine substructures equal to their own records; prefixes that double; exponents 1 and 2 |
| E6 decomposition | `python experiments/run.py e6` | 183 new abstractions; exponents 0.50 and 0.75 against the predicted 1 − 1/k |
| E7 what a finite record shows | `python experiments/run.py e7` | 𝔗 and 𝔓 from terminal records; 𝔒 of `sqrt2-digits` with its specification; `goldbach` undecided: 𝔓 if Goldbach's conjecture holds, 𝔒 otherwise |

## The studies of §6.9 (version 7 of the base paper)

Version 7 adds Section 6.9, on a synchronized passage and on inheritance across a new beginning;
Table 8 and Table 10 (row C7) list its two studies. Both have a design registered before their first
run; their numbers are in the README of each.

| Result | Command | What it prints | Test |
|---|---|---|---|
| Corollary 10: a passage is determined by its merge stream | `python experiments/passage/run.py` | `A1`–`A4` true: one passage under 31 schedules with the rhythm merge; 31 merge streams and 9 outcomes, each determined by its merge stream, with the snapshot merge; 16 outcomes read directly | `test_a_rhythm_merge_gives_one_passage_under_every_schedule`, `test_a_snapshot_passage_is_determined_by_its_merge_stream` |
| The waiting time of a passage | the same command | `B1`–`B3` true: p⁻ⁿ rounds for memoryless members, the maximum of n geometric waits for members that hold | `test_the_stored_results_confirm_every_hypothesis` |
| Lemma 8 and Corollary 11: what a successor must keep | `python experiments/inheritance/run.py` | `H0`–`H4` true: 114 targets in 47 records replay from their witness sets; with the skeleton the specification and boundary payloads suffice | `test_a_witness_set_suffices_and_the_skeleton_regenerates_the_rest` |
| Counterexample 6, executed | `python -m ztes run examples/inheritance/witness`; the study builds the two records | the naive verifier accepts both inherited records, the skeleton verifier only the complete one | `test_an_omitted_reading_needs_the_skeleton` |
| Why the skeleton is needed | `python experiments/inheritance/acceptances.py` | the 5 of 1,612 incomplete inheritances that the naive verifier accepted, each with inputs other than those tested | `test_the_studies_compute_their_stored_results_again` (slow) |

## A lineage of successors (§10.3 of version 7)

The open problem "Successive inheritance" of version 7 asks what happens across many successors.
The study [`experiments/lineage`](experiments/lineage/README.md) executes it with a design
registered before its first run; it is not part of version 7.

| Result | Command | What it prints | Test |
|---|---|---|---|
| The oracle and ZTES agree on what a holder can verify | `python experiments/lineage/run.py` | `L0` true: 2,140 cases, no disagreement under P1–P3 | `test_one_lineage_of_the_chain_agrees_with_the_verifiers` |
| Verifiability across ten transfers follows the predictions; recording the evidence again turns the loss from λ into λ^r | the same command | `L3` true; `L1` and `L2` true except 4 checks of Part B whose predictions lie below 1/N | `test_the_stored_results` |
| The newest rule is the most fragile | the same command | `L5` true: witness sets 12, 16, …, 48, nested; no lineage keeps the newest rule without the oldest | `test_the_grounds_of_the_newest_rule_reach_back_to_the_first_one` |
| Exact tails of the checks of one target | `python experiments/lineage/exact.py` | 300 checks; one with an exact probability below 0.01 | `test_the_study_computes_its_stored_results_again` (slow) |

## Order evidence for one admission

A verifier that holds the complete local streams but not their order needs confirmations of order to
know the outcome of a judgment (Q) and the history it rests on (B). The study
[`experiments/order-evidence`](experiments/order-evidence/README.md) repeats, on the unchanged
examples `payment` and `passage/snapshot`, the measurements of a manuscript in preparation, with a
design registered before its first run; it is not part of version 7.

| Result | Command | What it prints | Test |
|---|---|---|---|
| The second transfer: 168 orders, admitted exactly when the override precedes it | `python experiments/order-evidence/run.py` | `P1`–`P4` true: 100 admitted, 68 refused, in six intersections | `test_the_second_transfer_is_admitted_exactly_when_the_override_precedes_it` |
| The cost of the outcome and of the ground | the same command | `P5`, `P6` true: a = 1, b = 2, 3, 2; `S1`–`S3` true: with the rule of the scheduler b = 2 and K = 3 for the 30 orders between R₃ and F₃ | `test_the_middle_position_needs_three_confirmations_and_the_rule_makes_the_first_proof_dear` |
| Where no first proof avoids the excess | the same command | `F1`–`F3` true: 2 of 192 pairs, 46 with K_max > b | `test_the_stored_results` |
| One passage, ten histories | the same command | `N1`–`N4` true: a = 0; ten merge prefixes, b = 1 at the ends and 2 between | `test_the_passage_has_one_outcome_and_a_history_for_each_placement` |
| The stored results again | `python experiments/order-evidence/run.py --check` | `results agree` | `test_the_study_computes_its_stored_results_again` (slow) |

