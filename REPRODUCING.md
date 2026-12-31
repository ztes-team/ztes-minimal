# Reproducing the results of the papers

This page lists every result of the base paper that comes from this repository. For each it gives
the command that produces it, what the command prints, and the test that checks it. Section, table
and theorem numbers refer to version 8 of the base paper, *A Calculus of Execution for Interacting
Binary Relations* (Zenodo 2026; all versions: https://doi.org/10.5281/zenodo.20474341), whose labels from version 7 are unchanged.
For the companion preprint [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588),
see the evidence index of OEE Heuristic Agents ([map](docs/map.md#where-is-what)).

## Contextual reuse in §5.4

The [protocol and fixtures](experiments/contextual-reuse/README.md) distinguish
the condition on keys, the local equations of Proposition 21 and the equality of
successor prefixes (Corollary 14). Running the following test regenerates the three reports.

```bash
python -m pytest -q tests/test_contextual_reuse.py
```

## Projection, inspections and the scope of §§5.7 and 6.9

See [the scope guide](docs/calculus.md) for the hypotheses. Run these commands from the root of the repository.

```bash
python -m ztes run examples/inspection
python examples/inheritance/witness/projection.py
python experiments/inspection-evolution/run.py --check
python -m pytest -q tests/test_inspection.py tests/test_inspection_evolution.py tests/test_projection.py tests/test_admission_scope.py
python experiments/delay/run.py --fast
python experiments/separate-logs/run.py --check
```

The inspection plan has 14 entries. Its prefix test covers 69 orders at 16 cuts.
Counting each full schedule gives a separate sample of 140, including 40 admissions.
The evolution check uses the 69 prefixes for each of three governing versions.
The joint answer partitions have 5, 7 and 8 blocks as the requested family grows.
For the [construction and its replay control](experiments/inspection-evolution/README.md)
use the stored results in that directory. X18 uses the checkout’s convention for
line endings in the byte comparison against regenerated files.
The projection check distinguishes two source addresses at a common latest value.
The independent checks derive objections from 1,856 judgment tables with read relations,
including 496 instances satisfying the joint hypothesis. They also compare proposals made
on two copies for a common stream position (Corollary 15). The quick delay run covers
115 runs and differs from the complete replication with `--check`.

## All checks

```bash
pip install -r requirements.txt          # Python 3.12 or later
python -m pytest -q                      # includes the longer study replications
python -m pytest -q -m "not slow"        # a fast subset without the repeated runs by workers, about a minute
```

For the example plans below, `R2  replay of N events: OK` labels the default full check,
which also re-evaluates internal realizations. `Expect  OK` checks the declared end.
The agenda records are pinned by event count and digest in `tests/test_records.py`.

### Revisions used by OEE Heuristic Agents

For the heuristic laboratories, use the revision `db8926cf` pinned by OEE Heuristic
Agents. That revision and the archived tag `v0.1.4` report `0.1.3` in `pyproject.toml`.
Use the Git revision to identify the experimental code. The packaging label on the
current branch agrees with the citation metadata. The four SAT witness records
require the separate `v0.1.2` environment described in OEE Heuristic Agents.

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
| §8.5: governed repair of a binding, R2 across it | the same run | ontology v2 of `intervals` is recorded before the first interval; R2 replays every event, those before the repair under v1 | `test_dedekind_cut_repair` |
| §8.7, Table 7: factorization by reused certificates | `python -m ztes run examples/factorization` | h₁ = 2·3·5·7·11, h₂ = h₁·13, h₃ = h₂·17, h₄ = 17·19·23; 27 events | `test_factor_criterion_rejects_a_false_certificate` |
| §§4.3.4, 5.1 and 8.7, factorization through a selected view | `python -m ztes run examples/inspection` | one release of grade 1. The separate test covers 7 pending attempts, 32 refusals and 30 admissions | `tests/test_inspection.py` |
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
resolved against the context it finds (D1) may take another valid course. The original ten examples were
run under 40 random schedules each (400 runs) without a replay failure, and the nine of 0.1.0 also
with workers killed and started again; `docs/distribution.md` gives the details and the limits.

## The contributions of Table 10

| Contribution | Examples and limits |
|---|---|
| C1 Two interacting relations | `prime-witnesses` (the record resolves 10), `factorization` (certificates checked without search), `payment` (equal payloads, different grounds), `agent` (one proposal, three criteria of its own: ethics, ecology, energy) |
| C2 Relative minimality | `python -m ztes defects` distinguishes the verification modes. Governed changes in `sqrt2`, `dedekind-cut` and `tsp` illustrate admission under the preceding authority. |
| C3 Taxonomy of execution outcomes | `sqrt2` (a finite prefix of the unbounded bisection, class 𝔒), `dedekind-cut` (class 𝔓 and its governed repair); experiment E7: what a finite record shows, 𝔗 and 𝔓 from terminal records (𝔓 also in E4) |
| C4 Nondeterminism in the record | The worker tests check replay and the declared invariants. E6 compares verdicts under different schedules. X32 separates reference payload comparisons, address conflicts and replay on receiving copies. |
| C5 Method independence | one Z₀ for the original ten examples and inspection, with no code specific to any of them; `tests/test_config.py`: the same record in memory, on disk, on Redis, in process and over HTTP |
| C6 Reuse and pruning | `tsp` (448 of 720 subproblems), `tsp-bnb` (34 of 1,237 and 14 of 8,660 nodes), the 224 of 227 Pending evaluations of `tour` that stop before the body runs; experiments E3 (each value once, a new root continues the record) and E4 (only demanded arguments: 242 values for f(10⁹)) |
| C7 Inheritance | X1 tests witness sets. The two projection examples compare values and sources. X33 counts adjacent-entry certificates and distinguishes false verdicts from failed evaluations. |
| C8 Governance pattern | X18 and X22 test the governance pattern under the assumptions of their designs. |

See the [map](docs/map.md) for the contributions of OEE Heuristic Agents and
OEE Evolutive Consensus to the examples in Table 10.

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

## Registered studies

Seven studies answer questions of version 8 of the base paper. Each has a design registered before
its first run, an offline check (`run.py --check`) and tests; departures from a design are recorded in
its `DESIGN.md`. X1 and X2 are the studies of §6.9, listed in Table 8 and in row C7 of Table 10. X3 is
the study of the open problem "Successive inheritance" (§10.3, Table 8). X18 executes the governance
pattern of §5.6 (Definition 12c, Propositions 16 and 17, Lemmas 9 and 10) and X22 its spectral
reading (Lemma 11, §6.4). Both appear in Table 8 and in row C8 of Table 10. X32 examines
finite instances and controls for §5.7. X33 tests the evidence for one judgment under Corollary 12 (§6.9). Both appear in
Table 8 and in rows C4 and C7 of Table 10. X4, the order-evidence study, was registered and first run here and now
lives in OEE Blockchain, which reproduces it ([map](docs/map.md#repositories)). The [guide to the experiments](experiments/README.md#registered-studies)
states the question and the result of each.

| Result | Command | What it prints | Test |
|---|---|---|---|
| X1, Lemma 8 and Corollary 11: what a successor must keep | `python experiments/inheritance/run.py` | `H0`–`H4` true: 114 targets in 47 records replay from their witness sets; with the skeleton the specification and boundary payloads suffice | `test_a_witness_set_suffices_and_the_skeleton_regenerates_the_rest` |
| X1, Counterexample 6, executed | `python -m ztes run examples/inheritance/witness`; the study builds the two records | the naive verifier accepts both inherited records, the skeleton verifier only the complete one | `test_an_omitted_reading_needs_the_skeleton` |
| X1, why the skeleton is needed | `python experiments/inheritance/acceptances.py` | the 5 of 1,612 incomplete inheritances that the naive verifier accepted, each with inputs other than those tested | `test_the_studies_compute_their_stored_results_again` (slow) |
| X2, Corollary 10: a passage is determined by its merge stream | `python experiments/passage/run.py` | `A1`–`A4` true: one passage under 31 schedules with the rhythm merge; 31 merge streams and 9 outcomes, each determined by its merge stream, with the snapshot merge; 16 outcomes read directly | `test_a_rhythm_merge_gives_one_passage_under_every_schedule`, `test_a_snapshot_passage_is_determined_by_its_merge_stream` |
| X2, the waiting time of a passage | the same command | `B1`–`B3` true: p⁻ⁿ rounds for memoryless members, the maximum of n geometric waits for members that hold | `test_the_stored_results_confirm_every_hypothesis` |
| X3, the oracle and ZTES agree on what a holder can verify | `python experiments/lineage/run.py` | `L0` true: 2,140 cases, no disagreement under P1–P3 | `test_one_lineage_of_the_chain_agrees_with_the_verifiers` |
| X3, verifiability across ten transfers; recording the evidence again turns the loss from λ into λ^r | the same command | `L3` true; `L1` and `L2` true except 4 checks of Part B whose predictions lie below 1/N | `test_the_stored_results` in `tests/test_lineage.py` |
| X3, the newest rule is the most fragile | the same command | `L5` true: witness sets 12, 16, …, 48, nested; no lineage keeps the newest rule without the oldest | `test_the_grounds_of_the_newest_rule_reach_back_to_the_first_one` |
| X3, exact tails of the checks of one target | `python experiments/lineage/exact.py` | 300 checks; one with an exact probability below 0.01 | `test_the_study_computes_its_stored_results_again` in `tests/test_lineage.py` (slow) |
| X18, the authority over a criterion: under the five conditions no attack succeeds, and only the authority reaches what the criterion refuses | `python experiments/authority/run.py` | `P1`–`P3` hold: 2,800 scripts, ZTES and the oracle agree on every decision, I1 and I2 at every prefix | `test_every_registered_prediction_holds_in_the_stored_results`, `test_one_script_of_each_variant_agrees_with_the_oracle` |
| X18, each condition is necessary | the same command | `P4` holds: 122, 122, 141, 18 and 326 of 399 scripts violate S1 or S2 when a1, a2, a3, a4 or a5 is dropped; `P5`: 56 of 56 by workers | `test_a_forged_approval_differs_from_a_true_one_only_by_its_lineage` |
| X22, the spectral reading of the pattern of X18: the certificate as correlations, computed by a number-theoretic transform | `python experiments/spectral/run.py` | `P1`, `P2` hold: 490,074 coefficients in 4,795 records equal their integers; L3-I1, L3-I2 and L3-S2 agree with I1, I2 and S2 on every record | `test_every_registered_prediction_holds_in_the_stored_results` in `tests/test_spectral.py`, `test_the_transform_agrees_with_the_direct_sums` |
| X22, the filters of the anti-patterns and the attempts | the same command | `P3` holds: filters fire in 0, 0, 122, 141, 18 and 326 scripts (the conditions, ¬a1–¬a5); `P4`: 1,534 refused f, c and m each | `test_one_record_of_each_variant_is_read_as_stored` |
| X22, the cost of one correlation over all lags | the same command | counted multiplications for n = 1 to 64, directly and by the transform (with and without the scaling by 1/N) | `test_the_counted_operations_of_one_convolution` |
| X32, Theorem W | `python experiments/delay/run.py --check` | 323 determinate runs matched reference payload streams excluding profile, with order differences in 239 runs. The check at each address also covers versions and carried specifications. | `test_a_delay_changes_no_determinate_stream` |
| X32, Proposition 20 | the same command | Version and criterion checks passed for 41,934 address representatives from the first final copies. In 40 snapshot-named runs, judgments passed on every copy but full replay failed on a receiving copy in every run. | `test_x32_replay_modes_on_receiving_copies` |
| X32, Counterexample 7 | the same command | In 68 of 304 schedules of `change-foreign`, no read-respecting order passed the local index, version and criterion checks. All such orders passed for `change-own`. | `test_a_change_of_versions_belongs_to_the_stream_it_governs` |
| X32, Corollary 15(i): writing without agreement | the same command | In 160 of the 323 determinate runs, each determinate lineage had two workers with separate stores. All proposals for each stream position agreed on payload, version references and carried specifications. P8 includes a control outside W2 where separate copies propose different values for one account position. | `test_workers_of_a_determinate_lineage_write_the_same_record` |
| X32, Corollary 13: a worker is replaced without agreement | the same command | In 93,158 states of `withdrawal-successor` no address had conflicting contents. Compensation occurred exactly when distinct withdrawals p and q were admitted. | `test_a_worker_is_replaced_without_agreement` |
| X32, one account by three specifications | the same command | `P6`, `P7` hold: both withdrawals in 4 of 6 sequences without a rule; one with the account, the rule over claims, or a compensation | `test_the_rule_of_an_account_is_specified_and_not_given` |
| X32, Lemma 12 | the same command | 46,656 four-event instances with individual objections given in advance, 10,879 acyclic. Agreement with the order tests in 75 conflict-free final sets. | `tests/test_delay.py` |
| Supplement to X1 and §4.3.4, [projection](examples/inheritance/witness/PROJECTION.md) | `python examples/inheritance/witness/projection.py` | two equal latest readings give the same verdict at different addresses | `tests/test_projection.py` |
| X33, Corollary 12 | `python experiments/separate-logs/run.py --check` | The criterion recovered from its log accepted 4,099 in-scope entries in each of three joins. Adjacent certificates use 6,652 comparisons over 5,441 log occurrences in scope and 8,046 over 6,460 overall. Of 1,914 shifts, 1,090 yield false, 810 true and 14 fail during evaluation. | `tests/test_delay.py` |
| X33, the counts of §4.2.7 and §4.3.4 | the same command | `P4`, `P5` hold. Recovering the full cut from the grant certificate takes one further comparison. Before the change the fixed design needs one or two more for the full basis | `test_an_admission_replays_from_separate_logs` |
| X1–X3, X18, X22, X32 and X33, the stored results again | `python experiments/<study>/run.py --check` | `all results agree` (X1, X2), `results agree` (X3, X18, X22, X32, X33) | `test_the_studies_compute_their_stored_results_again`; `test_the_study_computes_its_stored_results_again` in `tests/test_lineage.py`, `tests/test_authority.py` and `tests/test_spectral.py` (slow) |
