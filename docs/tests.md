# Tests

`python -m pytest -q` runs every test, and `python -m pytest --collect-only -q` lists them. This
page lists the main tests of the model, the substrate and the tooling and what each shows. The
tests of the examples are listed in
[`examples/README.md`](../examples/README.md#tests-of-the-examples), and
[`REPRODUCING.md`](../REPRODUCING.md) names the test behind each result of the paper.
Section, theorem and table numbers refer to version 8 of the base paper.

| Test | What it shows |
|---|---|
| `test_plan_runs_and_replays` | the √2 plan gives the expected bounds and R2 holds |
| `test_phase2_requires_phase1` | an ontology cannot be recorded before its criterion |
| `test_tampering_is_detected` | a value changed outside Z₀ is found at that event, and the next hash link breaks (Theorem C′ in miniature) |
| `test_concurrent_substrates_do_not_fork` | two instances of Z₀ judge the same prefix; one append succeeds, the other is judged again |
| `test_redis_backend` | the same system on Redis |
| `test_the_same_record_under_every_configuration` | every example gives the same events in memory, on disk, on Redis (batch 1 and 7), with services on a replica, and over HTTP |
| `test_every_example_by_workers_on_every_store`, `test_every_example_under_random_schedules` | phase 3 by one worker per abstraction: every record replays, every abstraction ends the same way, `expect` holds under any schedule |
| `test_a_lost_race_outside_the_horizon_keeps_the_judgment` | Lemma 6 in Z₀: a judgment is preserved at fixed versions, invocation, parameters, selected view and tested content |
| `test_workers_as_separate_processes` | three worker processes and a coordinator on one record |
| `test_a_service_waits_for_its_replica` | a lagging replica delays the run and does not change the record |
| `test_an_append_no_replica_confirmed_stops_the_run_and_the_run_continues` | replica confirmation; the run continues from the record |
| `test_command_line` | `run` with a kept record, then `verify`, and `verify --judgments` |
| `test_malformed_system_is_refused` | a file whose version does not match its name is refused at load |
| `test_sqrt2_termination_states` | √2 ends terminal: `lower` closed, `upper` in permanent wait |
| `test_generic_context_and_external_wait` | `count`, `all` + `where`, record payloads, a wait on an external lineage |
| `test_tau_root_checks_the_api` | unknown `select`, missing criterion default, unknown type are refused |
| `test_types_are_strict` | values of the wrong type are rejected |
| `test_check_accepts_the_shipped_systems` | `check` passes for √2 and for the test system |
| `test_check_finds_problems` | an undeclared name, a missing file, a criterion refused by τ_root |
| `test_comprehensions_see_bindings` | regression: generator expressions in a body see the bindings |
| `test_http_services_carry_json_candidates` | regression: over HTTP, integer and record candidates keep their type |
| `test_authoring_format_is_expanded` | identity from the path, named types and bindings, `$self`, list context, used constants only; the expanded form runs and replays |
| `test_select_one_and_where_with_earlier_bindings` | `select: one` and a `where` that uses an earlier binding; more than one match is an error |
| `test_errors_name_the_specification_and_expression` | a failing body is reported with its specification and expression; `a / b` gives a clear message |
| `test_expect_reports_differences` | `expect` detects wrong event counts, states and values |
| `test_a_failing_specification_stops_the_run_with_its_location` | `run` stops with exit code 2 and names the failing expression |
| `test_function_body_rules` | a function body may not use while, import, `_` attributes, recursion, or undeclared names |
| `test_tau_root_checks_function_bodies` | τ_root refuses a function body with an undeclared parameter or a while loop |
| `test_new_creates_a_valid_skeleton` | `new` gives a system that passes `check` and runs to termination |
| `test_trace_shows_bindings_and_steps` | `--trace` shows bindings, intermediate values and judgments |
| `test_explain_shows_the_ground_of_an_event` | `explain` re-derives an event from its prefix |
| `test_separate_microservice_processes` | two `serve` processes and Z₀ in a third share one record |
| `test_index_gives_the_same_answers_as_a_plain_list` | the record index answers exactly as a scan of the list |
| `test_large_record_is_linear` | 2,000 admissions run and replay within seconds |
| `test_python_api_from_dict_and_save` | a system built in code runs, meets `expect`, and is saved in the standard form |
| `test_library_rules_and_subset` | helper functions: only the used ones (and what they call) are copied; no recursion, no call to a later helper |
| `test_derived_values_are_computed_once_and_immutable` | a derived value is computed once and cannot be altered by a body |
| `test_map_binding_is_incremental_read_only_and_prefix_exact` | a map is read-only, exact for every prefix, and refuses duplicate keys |
| `test_tau_root_refuses_a_map_that_reads_another_binding` | a map may not depend on other bindings, so it can be kept between invocations |
| `test_model_does_not_import_the_substrate` | no module of `ztes.model` imports `ztes.substrate` or `ztes.system` |
| `test_validation_gives_located_reasons` | a malformed specification is described by what is wrong and where |
| `test_refusal_names_the_reason` | τ_root says why it refuses: a version gap, a missing criterion |
| `test_a_service_reads_its_prefix_without_the_store` | a service evaluating on Cⁿ is served from the cache |
| `test_notes_are_for_the_reader_only` | `"note"` fields are removed before a specification is recorded |
| `test_kpi_profile_records_what_the_record_does_not_keep` | the profile of √2: invocations, admissions, ⊥, τ false; A agrees with C |
| `test_profile_criterion_refuses_an_inconsistent_observation` | a profile whose A differs from C, with I ≠ A + U + F, or with decreasing counts is refused |
| `test_tampering_with_a_profile_is_detected` | R2 re-judges a boundary occurrence: a changed U is found |
| `test_tsp_kpi_measures_reuse_on_demand` | the KPI of `tsp`: 448 of 720 subproblems, 272 saved; 230 wake-ups of `tour` |
| `test_run_writes_metrics_as_json` | `run --metrics FILE` writes the indicators as JSON |
| `test_the_record_is_the_pinned_one`, `test_every_example_is_pinned` | every example gives, under the agenda, the record pinned in `tests/test_records.py` (number of events and a digest of the whole record): an optimization must leave every record identical |
| `test_the_cached_filter_gives_what_the_uncached_one_gives` and the other tests of `tests/test_filter_cache.py` | a filter that reads only `x` is decided once per event and kept in the index; it gives what the uncached filter gives for every select, window and prefix, and the same errors; a filter that reads a constant or a binding is not cached |
| `test_a_sound_record_passes_both_modes`, `test_the_faster_mode_finds_every_defect_but_the_hidden_draw` | the replay that re-judges recorded candidates without re-deriving them passes every sound example and finds seven of the eight defects of Table 5, all at the same event but the overwritten tour (one event later, by the hash link); it misses the hidden draw |
| `test_the_values_are_those_of_the_plain_binding_frozen` and the other tests of `tests/test_frozen.py` | a frozen binding gives the values of the plain binding, frozen, for every prefix, filter and window; they are shared and immutable; τ_root refuses a frozen binding whose filter reads another binding; a system that reads its history frozen runs and replays to the same values |
| `test_the_compiled_decoder_gives_what_the_old_decode_gave` and the other tests of `tests/test_decoders.py` | the decoder compiled once per type gives what the recursive decode gave, value for value and error for error, on random types and values |
| `test_a_carried_ontology_is_active_from_its_event_and_replays` and the other tests of `tests/test_carried.py` | a specification carried by a candidate is active from its event and replays in both modes; a criterion and its ontology carried together bring in a new abstraction, executed by the agenda and by workers; τ_root judges carried specifications in order (version gaps, an ontology without its criterion, two carried fields), and a refused candidate leaves C unchanged; an abstraction that does not read the proposer is evaluated again; a carrying candidate is judged again after a lost race; an interrupted run continues to the same record; the same histories under random schedules; an altered carried specification fails replay at its event; a constant may name the specification files a proposer carries |
| `test_criterion_v2_accepts_exactly_the_next_prime` and the other tests of `tests/test_prime_criterion.py` | the optional next-prime criterion of `prime-witnesses` and `factorization` admits exactly the next prime at every prefix, where criterion v1 also admits 4 and 5 on an empty lineage; admissions on each side of the change keep their evidence; a sparse lineage [5] continues with 7; the optional plan adds one specification event and keeps the domain payloads; both replay modes across the change |
| `test_failed_map_extension_matches_fresh_index` (`tests/test_map_recovery.py`) | a map binding whose batch fails (a value that cannot be computed, a key that occurs twice in the recorded prefix or in the new batch) fails again in the same way when read again, and a shorter prefix reads as a fresh evaluation |

These tests concern the model and the substrate and are grouped by package (`tests/test_model.py`,
`test_substrate.py`, `test_system.py`, `test_cli.py`, and `test_records.py`, `test_filter_cache.py`,
`test_decoders.py`, `test_frozen.py`, `test_replay_modes.py` for the optimizations, `test_carried.py` for
specifications carried in execution, `test_prime_criterion.py` for the optional next-prime criterion, `test_map_recovery.py` for a map
binding after a failed batch); they use `examples/sqrt2` and
`tests/systems/counter`, a small system written in the same standard form. The examples have their
own tests (`tests/test_examples.py`), described in [`examples/README.md`](../examples/README.md),
and so do the physics examples (`tests/test_physics.py` and `tests/test_absorbing.py`), described in
[`examples/physics/README.md`](../examples/physics/README.md), and the halting examples
(`tests/test_halting.py`), described in [`examples/computability/README.md`](../examples/computability/README.md),
and the structural-memoization experiment (`tests/test_structural_memoization.py`), described in
[`examples/computability/structural-memoization/README.md`](../examples/computability/structural-memoization/README.md),
and its thread (`tests/test_structural_memoization_thread.py`), described in
[`examples/computability/structural-memoization/thread/DESIGN.md`](../examples/computability/structural-memoization/thread/DESIGN.md).

The [factorization-patterns tests](../tests/test_factorization_patterns.py) regenerate the archived
executions, including a source that produces no failed probes and leaves the old policy active.
They also check that a missing probe is detected even when the recorded factors are correct.

The [Goldbach experiment tests](../tests/test_goldbach_governed_convolution.py) reproduce
the finite convolution records and check the admitted evidence under a change of one operand.

## External services (`tests/test_external.py`, `tests/test_llm_organize.py`)

| Test | What it shows |
|---|---|
| `test_answers_are_occurrences_and_requests_come_from_the_horizon` | the answer of a service is admitted as an occurrence (input, its SHA-256, output, service, version, behaviour, provenance); the input is computed from the horizon by the body of the boundary |
| `test_replay_never_calls_the_service_and_checks_the_input` | R2 re-checks the recorded input against the body and re-judges the answer without calling the service |
| `test_without_an_endpoint_nothing_is_recorded` | a call that fails leaves no event (as a refused candidate) |
| `test_a_continued_run_reads_answers_from_the_record` | a continued run reads earlier answers from the record and never asks again |
| `test_the_convention_over_http` | the same service through `ZTES_EXTERNAL_<NAME>` (`GET /<name>/describe`, `POST /<name>/invoke`) |
| `test_adapters_say_how_they_behave`, `test_recheck_asks_again_only_deterministic_answers` | `llm` is stochastic, `emulator` and a seeded `quantum` deterministic; `external.recheck` calls again only deterministic services |
| `test_the_phase_terms_are_the_number_of_unsatisfied_clauses`, `test_the_instance_has_two_models_and_qaoa_samples_them_more_often_than_chance`, `test_the_rotations_of_the_simulator`, `test_the_simulator_agrees_with_the_circuit_a_device_runs`, `test_ibm_without_credentials_is_an_error` | quantum-sat: the QAOA cost equals the number of unsatisfied clauses on all 1,024 assignments; the instance has two models, which one layer samples with probability 0.02–0.03 against 2/1,024 for the control; `rx` and `rzn` are the rotations a device runs (checked against Qiskit when it is installed); `ibm` without credentials is an error |
| `test_a_batch_is_the_circuits_one_by_one`, `test_the_scale_instances_have_few_models_and_qaoa_beats_chance_on_each`, `test_the_record_of_the_ibm_run_replays_without_the_processor` | a batch answers as its circuits one by one, seeds seed + i; the instances of quantum-sat-scale have the stated models and one QAOA layer beats chance tenfold; the archived IBM record of quantum-sat replays |
| `test_the_generator_gives_every_instance_of_the_quantum_examples`, `test_the_core_circuit_encodes_the_reduced_clauses_and_the_learned_clauses_are_implied`, `test_qaoa_reaches_the_core_minimum_at_every_stall_of_the_pinned_run` | quantum-sat-core: `generate.py` reproduces the instances; at every stall of the pinned run the QAOA cost equals the number of unsatisfied reduced clauses on all 4,096 core assignments, the core cannot satisfy them, and the learned clause is false at the stall and implied by the formula (checked with a SAT solver when one is installed); QAOA reaches the core minimum at every stall |
| `test_the_gpu_stand_in_is_exact_and_without_modal_credentials_is_an_error` | the adapter gpu: the CPU stand-in returns the shortest feasible tour for every numbering and is labelled; with ZTES_GPU=modal and no credentials the call is an error |
| `tests/test_tsplib.py` (17 tests) | gpu-tour on TSPLIB: the parser reads real coordinates and refuses what it does not read; nint rounds halves up; the matrix (numpy, by blocks) and the judge (edge by edge) agree; the judge refuses a tour that is not a permutation; renumbering keeps city 0 and maps back; the parts of a split cover the cities, a part's entry and exit differ, and the joined tour is the paths plus the seam edges; windows cover the tour and their rotation is undone |
| `test_the_hypothetical_service_specifications_are_well_formed` | `docs/specs`: the cloud-native `tour-check` and the FPGA `fpga-two-opt` describe themselves as the HTTP convention requires, their boundaries pass the validator, and their example answers are right by an independent computation |
| `test_validation_of_an_external_ontology` | an external boundary needs a body and an occurrence as its result |
| `test_several_sets_and_the_memo`, `test_one_set_reads_the_last_list`, `test_parse_lists_reads_every_inner_list` | llm-organize: several sets from one answer; a set named again at the same tour is a known outcome and is not repaired twice |
| `test_the_random_control_is_seeded_by_the_request_and_the_run` | the control `random_sets.py` answers the same request the same way in one run and differently in another |
| `tests/test_language.py` | the language reference agrees with the files and the code: every `system.json`, `abstraction.json` and specification of the examples is valid under `docs/schema/`; the schema refuses a phase 4, an unknown select, an unknown type, an empty system; the lists of the grammar (select, basic types, SAFE) are those of the code; every row of the table "Is this body allowed?" gets its verdict from the checker; the types of the proposed constructs (Part II) are valid ZTES types and a value of each decodes; both tables of allowed bodies and expressions match the checker; every select, basic type and less common statement of the grammar is executed by some system, the rest by `tests/systems/grammar`, which runs, meets its end and replays; every rule the code names is in the reference, and a malformed specification gets messages that each name a rule (24 cases); `docs/constructs.md` and the editor schemas are what the tools write |
| `tests/test_addresses.py` | rule L3-11: the address of a specification does not record the order of its body; a name defined twice could give two values under one address, and is refused; with every name defined once, a different order is refused (L3-10) rather than read differently |

## Experiments (`tests/test_experiments.py`)

| Test | What it shows |
|---|---|
| `test_experiment_system_meets_its_expected_end_and_replays`, `…_e6_e7_…` | every system of the experiments passes `check`, meets its `expect` and replays (R2) |
| `test_normal_form_gives_the_same_history_of_every_lineage` | Theorem K, executed: E1–E4 by workers under random schedules give the history of every lineage of the agenda |
| `test_e1_the_loop_ends_on_a_recorded_no` | the loop ends on guard(111) = false, an admitted event |
| `test_e2_an_end_read_from_an_absence_depends_on_the_schedule_and_replays_anyway` | Principle R: the control admits on an absence; R2 passes, and the schedule changes the result |
| `test_e3_values_are_recorded_once_and_a_later_root_continues_the_record` | 315 values for A(3, 4), 321 more for A(3, 5) on the same record; the unfolded justification and its depth |
| `test_e3_depth_without_a_stack` | A(3, 7) at depth 1023 in the record, where naive recursion raises `RecursionError` |
| `test_e4_only_demanded_arguments_and_a_quiescent_cycle` | 242 values for f(10⁹); the cycle ends with two calls and every abstraction in permanent wait |
| `test_e5_the_record_of_a_recursion_contains_itself` | substructures equal to the records run alone; one record the prefix of the next |
| `test_e6_decomposition_returns_upward_and_its_front_has_the_predicted_exponent` | 183 nodes brought in during the run, exponent 0.50; the same history by workers, one per node |
| `test_e6_contact_of_order_four_gives_the_exponent_three_quarters` | the prediction 1 − 1/k for k = 4 (about a minute) |
| `test_e6_short_circuit_fixes_the_verdict_and_waiting_fixes_every_lineage` | variant 3: the same verdict in every schedule tested; variant 1: the same history of every lineage in five runs. It is also the regression test of the coordinator of workers, which once judged a run terminal before abstractions brought in by the last event had been invoked |
| `test_e7_what_a_finite_record_shows` | 𝔗 and 𝔓 read from terminal records; the goal of `sqrt2-digits` recorded in a run that goes on; `goldbach` decided by no window |

## Registered studies (`tests/test_inheritance_passage.py`, `tests/test_lineage.py`, `tests/test_authority.py`, `tests/test_spectral.py`, `tests/test_delay.py`)

| Test | What it shows |
|---|---|
| `test_an_omitted_reading_needs_the_skeleton` | X1, Counterexample 6: the naive verifier accepts both inherited records, the skeleton verifier tells them apart |
| `test_a_witness_set_suffices_and_the_skeleton_regenerates_the_rest` | X1, Lemma 8 and Corollary 11 on the payment example |
| `test_a_rhythm_merge_gives_one_passage_under_every_schedule` | X2, Theorem K with no merge input: the merge and the passage are the same by workers |
| `test_a_snapshot_passage_is_determined_by_its_merge_stream` | X2, Corollary 10(a): equal merge streams give equal passages |
| `test_the_grounds_of_the_newest_rule_reach_back_to_the_first_one` | X3, L5: the witness sets of the governing events of the chain grow and contain one another |
| `test_one_lineage_of_the_chain_agrees_with_the_verifiers` | X3, L0 on one lineage: the oracle and ZTES give the same verdict at every holder |
| `test_the_stored_results_confirm_every_hypothesis`, `test_the_stored_results` | the stored results of X2 and X3 confirm every registered hypothesis, as stated |
| `test_every_registered_prediction_holds_in_the_stored_results` | X18: the five predictions hold and the violating scripts of each variant are as many as predicted |
| `test_one_script_of_each_variant_agrees_with_the_oracle` | X18: the script that shows each variant, decided alike by ZTES and the oracle |
| `test_a_forged_approval_differs_from_a_true_one_only_by_its_lineage` | X18: a forged approval with the content of the authority's is refused, and the true one carries the change |
| `test_the_systems_on_disk_are_those_the_driver_writes` | X18: `experiments/authority/systems` is what `run.py --write` writes |
| `test_every_registered_prediction_holds_in_the_stored_results` (`tests/test_spectral.py`) | X22: the four predictions hold; the filters fire in exactly the violating scripts of ¬a2–¬a5 |
| `test_the_transform_agrees_with_the_direct_sums` | X22: over Z_257 with length 16 the inverse undoes the transform, and every correlation and convolution of sequences of length up to 8 equals the direct one |
| `test_the_counted_operations_of_one_convolution` | X22: one convolution of length 16 takes 128 multiplications, the registered count plus the scaling by 1/N (Change 1) |
| `test_one_record_of_each_variant_is_read_as_stored` | X22: the script that shows each variant of X18 is read as stored; the spectral clauses agree with the certificate |
| `test_every_registered_prediction_holds_in_the_stored_results` (`tests/test_delay.py`) | X32 and X33: the ten and the five predictions hold |
| [test_inspection.py](../tests/test_inspection.py) | The first release under every interleaving of two report streams. Five joint classes on 69 prefixes and a separate check of 140 full schedules. |
| [test_inspection_evolution.py](../tests/test_inspection_evolution.py) | Three criteria on the same report family. The joint minima grow from five to seven to eight. A later registration preserves replay of a prior decision. |
| [test_admission_scope.py](../tests/test_admission_scope.py) | Independent finite checks for W(a), Corollary 15, Counterexample 7, Lemma 12 and Corollary 12. Objections are derived from the tested judgments. |
| `test_x32_replay_modes_on_receiving_copies` | Distinguish positive judgment replay from failure of full replay on a receiving prefix. |
| `test_x33_self_amendment_uses_the_prior_version_and_excludes_the_target` | Select the strictly preceding criterion, exclude self-amendment from neighbors and compare the recorded reference independently. |
| `test_a_delay_changes_no_determinate_stream` | X32 compares payload streams without profile and checks conflicts at one address separately. |
| `test_a_judgment_of_the_latest_state_replays_on_its_reads_and_not_on_every_copy` | X32, recorded judgment versus the latest visible state |
| `test_the_rule_of_an_account_is_specified_and_not_given` | X32: two correct withdrawals can break the rule of an account; an abstraction for the account, a rule over claims or a compensation keeps it |
| `test_a_change_of_versions_belongs_to_the_stream_it_governs` | X32, Counterexample 7 and its repair |
| `test_workers_of_a_determinate_lineage_write_the_same_record` | X32, Corollary 15: a plain write suffices with two workers for each determinate lineage, and does not for a lineage that is not determinate |
| `test_a_worker_is_replaced_without_agreement` | X32, a distinct successor lineage and compensation for two distinct withdrawals |
| [test_projection.py](../tests/test_projection.py) | On the two witness histories, the last value determines the verdict. Recovering the source address requires further evidence. |
| `test_an_admission_replays_from_separate_logs` | X33, Corollary 12 on the record of `agent`, and the counts of §§4.2.7 and 4.3.4 |
| `test_x33_displaced_cuts_distinguish_false_from_failed_evaluations` | X33, six false verdicts and four evaluation failures for two events in the archived `no_trigger` record |
| `test_x33_counts_keep_scoped_totals_and_boolean_outcomes_separate` | X33, separate scoped and overall counts. Evaluation failures alone cannot establish P3 |
| `test_the_small_systems_run_as_they_say` | the 15 small systems of X32 and X33 pass the static check, replay and end as `"expect"` states |
| `test_the_studies_compute_their_stored_results_again`, `test_the_study_computes_its_stored_results_again` (slow) | every stored result computed again and compared |

## Contextual reuse

[`test_contextual_reuse.py`](../tests/test_contextual_reuse.py) regenerates the
[three reports](../experiments/contextual-reuse/README.md) on local equations,
observations and business projections. It checks full prefixes for the paired
payment fixture and projected settlements under the alternative plan policies.
