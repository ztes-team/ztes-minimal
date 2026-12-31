# Changelog

Section, theorem and table numbers refer to version 8 of the base paper, *A Calculus of Execution
for Interacting Binary Relations* (all versions: https://doi.org/10.5281/zenodo.20474341), whose labels from version 7 are
unchanged. The entries of earlier versions keep the version of the paper they cited then.

## Versions at a glance

| Version | Date | In short | DOI |
|---|---|---|---|
| 0.1.7 | 2026-12-31 | the registered studies X32 (records kept in copies that lag; one account specified in three ways) and X33 (replay from separate logs) of version 8; the reuse of a computation and two inspections under changing criteria | [10.5281/zenodo.25838893](https://doi.org/10.5281/zenodo.25838893) |
| 0.1.6 | 2026-12-24 | the registered studies X3 (a lineage of successors), X18 (the authority over a criterion) and X22 (its spectral reading); X4 (order evidence) registered here and moved to OEE Blockchain; the documentation reorganized, links to other repositories only in `docs/map.md` | [10.5281/zenodo.25642724](https://doi.org/10.5281/zenodo.25642724) |
| 0.1.5 | 2026-12-23 | the registered studies X1 (inheritance) and X2 (synchronized passage) of §6.9 of version 7 | [10.5281/zenodo.25577484](https://doi.org/10.5281/zenodo.25577484) |
| 0.1.4 | 2026-12-15 | external services (language models, a GPU solver, quantum processors); the language reference; the map of the work; CC BY 4.0 for records and results | [10.5281/zenodo.25256193](https://doi.org/10.5281/zenodo.25256193) |
| 0.1.3 | 2026-11-28 | physics and computability on the record; a guide to the examples; every result of the paper in REPRODUCING | [10.5281/zenodo.24634452](https://doi.org/10.5281/zenodo.24634452) |
| 0.1.2 | 2026-11-27 | E7, what a finite record shows about Theorem 4; claims about schedules name fair or tested schedules | [10.5281/zenodo.24608321](https://doi.org/10.5281/zenodo.24608321) |
| 0.1.1 | 2026-11-26 | the tenth example `agent`; seven experiments on control as interacting relations; workers adopt carried abstractions | [10.5281/zenodo.24563789](https://doi.org/10.5281/zenodo.24563789) |
| 0.1.0 | 2026-11-21 | Z₀ with Axiom 0 and τ_root, replay under R2, nine examples, eight defective mechanisms | [10.5281/zenodo.24416120](https://doi.org/10.5281/zenodo.24416120) |

## Unreleased

* Version 8 of the base paper is published (https://doi.org/10.5281/zenodo.25839099). The README, `CITATION.cff` and
  REPRODUCING cite it by its own DOI. The DOI of 0.1.7 is recorded.

## 0.1.7 (2026-12-31)

The repository follows version 8 of the base paper, which gained §5.7 (records kept in copies),
Corollary 12 (§6.9), the reuse of a computation (§5.4) and the two inspections (§8.7). No specification, address or record of an earlier version changes, and neither does
the code of Z₀.

* **Study X32, delay is latency** ([README](experiments/delay/README.md)). Every abstraction works on a store of its
  own with the unchanged Z₀; events travel between the stores with random delays, and no insert is
  conditional between two workers. In 323 runs of nine determinate systems, with up to two workers for a
  lineage and crashes, all copies end with the streams of one shared store (Theorem W). Every judgment of all
  483 runs replays on its reads (Proposition 20). Eleven small systems are followed through every sequence of steps:
  a change of versions from another stream (Counterexample 7), the replacement of a worker without any agreement (Corollary 13), and one
  account that the system keeps by an abstraction, by a rule over recorded claims, or by compensation. The
  relation of Lemma 12 agrees with a search through all orders.
* **Study X33, replay from separate logs** ([README](experiments/separate-logs/README.md)). On the 47 records of X1 every
  admission whose criterion reads no order between logs is judged again from its declared logs, joined without regard to
  the original order (Corollary 12). Three small systems give the least numbers of comparisons behind "Equality in the
  reduct" (§4.3.4) and "A rule as governance or as data" (§4.2.7).
* **X33, a corrected count.** The control that moves a cut by one event counted a failed evaluation as a changed
  verdict. Of 1,914 moves, 1,090 change the verdict, 810 keep it and 14 cannot be evaluated; the first count was 1,104. The
  five predictions hold as before. The driver also takes the criterion from the log of declarations and compares its
  address with the recorded one. The [design](experiments/separate-logs/DESIGN.md#changes) records the correction, and commit `3716f38` keeps the
  first results.
* **X32, two modes of replay on a copy.** The study reports judgment replay and full replay separately. In
  `snapshot-named` every judgment replays on every copy, but the ontology counts the reports it finds, so the full
  replay fails on some copy in each of the 40 runs. No result changes.
* **Contextual reuse** ([README](experiments/contextual-reuse/README.md)). Finite checks and paired payment runs for §5.4: when a key
  suffices, when a changed computation preserves every observation (Proposition 21), and what the record keeps of it
  (Corollary 14).
* **Two inspections** ([design](examples/inspection/DESIGN.md), [extension](experiments/inspection-evolution/README.md)). A release decided from two
  reports, under three successive criteria: five classes of report histories suffice for each criterion, seven for the first
  two together and eight for all three (§8.7). [Two equal readings](examples/inheritance/witness/PROJECTION.md) illustrate §4.3.4.
* **Writing without agreement** (Corollary 15). `tests/test_admission_scope.py` checks it on 343 small systems over
  every schedule of two workers; X32 is its larger execution. The same file checks Theorem W(a), Counterexample 7, Lemma 12 and Corollary 12 independently of the drivers.
* **Documentation.** [`docs/calculus.md`](docs/calculus.md) says where the calculus ends and an application begins. `docs/distribution.md` says
  what a record kept only in copies needs from a store and from a specification, and what belongs to the system. The
  terms follow version 8 of the paper: the event horizon holds every event of the declared lineages, and an invocation
  selects its view from it. The DOIs of 0.1.6 and of OEE Evolutive Consensus 0.1.0 are recorded.

## 0.1.6 (2026-12-24)

* **References and authorship.** Every reference to the base paper is to its version 8 (all versions:
  https://doi.org/10.5281/zenodo.20474341), whose labels from version 7 are unchanged; the designs of X1–X3, X18
  and X22 record the change of citation under Changes. The ZTES team is the author in
  `pyproject.toml` and `LICENSE`, as in `CITATION.cff`. The map names the fifth repository, OEE
  Evolutive Consensus, and the registered studies have one section, `#registered-studies`, in
  `experiments/README.md` and `REPRODUCING.md`. `requirements-lock.txt` records the environment in
  which the tests passed. The README, `docs/substrate.md` and `docs/external-services.md` state that a
  carried specification is code and must come from a trusted source.
* **Rule L3-11: a name is defined once in a specification.** The address of a specification is
  computed from canonical JSON with the keys sorted, so it does not record the order of constants,
  derived values, bindings and body expressions; derived values, `where` filters and body
  expressions are evaluated in that order.
  * A specification that defined a name twice could have two meanings under one address. For example,
    the body `{"b": "a", "a": "a + 1", "result": "b"}` gives 1, and the same body with its keys
    sorted gives 2.
  * Now no derived value, binding, candidate or body expression may take the name of a constant, a
    derived value, a binding, the candidate or a function (`validation.py`, `docs/language.md`).
  * With every name defined once, a different order either gives the same values or uses a name
    before it is defined, which L2-3, L3-4 and L3-10 refuse; a record kept with sorted keys therefore
    fails replay instead of being read differently.
  * None of the 1,477 specifications of the 77 systems of the five repositories of the ZTES team
    defines a name twice, so no address and no record changes (`tests/test_addresses.py`).
  * Found by study X5 of OEE Evolutive Consensus, whose archive with sorted keys kept every address
    and hash link but did not replay.
* **Documentation.** The registered studies form one section in `experiments/README.md` and in
  `REPRODUCING.md`, with their labels in the titles of their READMEs. `examples/README.md` groups the
  systems in three tables: the ten examples of Table 8, the systems of §6.9 and the studies, and the
  external services. The README lists every document once and the repository by directory; the
  glossary has the terms of §6.9 and of the studies, and `docs/tests.md` their tests. Links to the
  other repositories are only in `docs/map.md`, which names the third repository, OEE History and
  Creation (formerly `seobe`). A table of versions opens this changelog. The README states the
  collective authorship of the ZTES team and how AI assistants were used, and its notice states
  that this is research software provided as is, in the same words as the other repositories.
* **Citation.** `CITATION.cff` and `.zenodo.json` name the ZTES team as the author, as the README
  does; the members of the team are listed on the page of the organization.
* A registered study of order evidence (X4). A verifier that holds the complete local streams of a
  record but not their order asks how many confirmations of order it needs for the outcome of one
  judgment and for the history it rests on. On the unchanged examples `payment` (168 orders, and 136
  under a rule of the scheduler) and `passage/snapshot` (46 placements of the passage) it repeats the
  measurements of a manuscript in preparation; all 16 registered predictions hold. It was registered
  and first run here, then moved with its history to OEE Blockchain, the supplement of the paper it
  serves, and is not part of this release.
* A registered study of the open problem "Successive inheritance" of the base paper (§10.3),
  `experiments/lineage` (X3), with the system `examples/lineage/chain` (ten generations, pinned in
  `tests/test_records.py`) and `tests/test_lineage.py`. A lineage of ten holders passes a record on
  over a lossy channel under four policies: copy, skeleton, skeleton with recomputation, and
  recording the evidence again. The oracle and ZTES agree in all 2,140 sampled cases; L3 and L5 hold;
  L1 and L2 hold except 4 checks of Part B whose predictions lie below 1/N, where the registered
  normal approximation does not apply (`exact.py`). The registered standard error omitted a factor
  √N and was corrected after a first run of Part B (`DESIGN.md`, Changes).
* A registered study of one pattern behind three debates on agentic AI, `experiments/authority`
  (X18), with `tests/test_authority.py`. An agent judged by a criterion tries to change it, or to
  speak for the authority over it: the pattern has seven roles in the sense of Definition 12a, five
  conditions of applicability and a certificate in the sense of Proposition 14. Every script of
  length up to 4 over an alphabet of seven items (2,800) runs under the five conditions, and every
  script of length up to 3 (399) under each variant that drops one of them, beside an oracle in plain
  Python. All five registered predictions hold: no attack succeeds under the five conditions and only
  the authority reaches what the criterion refuses; dropping any one condition lets exactly the
  predicted scripts through. Without the condition on the binding of the roles to lineages, the
  certificate holds while the attack succeeds. Six systems, one per variant, are in
  `experiments/authority/systems`.
* A registered study of the spectral reading of that pattern, `experiments/spectral` (X22), with
  `tests/test_spectral.py`. The pattern is a building concept of the calculus; the reading is an
  analytic option beside it and decides no admission. The records of X18 are reduced to sequences of
  roles, and the certificate, the filters of the anti-patterns and the counts of refused attempts
  are computed as correlations by a number-theoretic transform of length 16 over the integers modulo
  257, beside the direct sums. All four registered predictions hold: the spectral certificate agrees
  with the certificate on all 4,795 records, every residue equal to its integer; the filters find
  exactly the scripts in which an attack succeeded, except under the variant that drops the binding
  of the roles, where the forgeries are invisible to the reading as to the certificate; the attempts
  count 1,534 refusals of each kind. A table of counted operations shows when one correlation over
  all lags is cheaper by the transform; for these short records it never is. The registered count
  left out the scaling of the inverse transform, which the table adds (`DESIGN.md`, Change 1).
* The base paper is cited by version 7 of its preprint on Zenodo (https://doi.org/10.5281/zenodo.25579819),
  in place of version 6 (https://doi.org/10.5281/zenodo.24665076). Version 7 keeps every section, theorem,
  corollary and table number of version 6 and adds Section 6.9 (Lemma 8, Corollaries 10 and 11,
  Counterexample 6) and Definitions 12a and 12b; the numbers used in this repository are unchanged.
* `examples/README.md` names the rows `passage` and `inheritance` of Table 8 for the systems of
  §6.9, which version 7 lists there.

## 0.1.5 (2026-12-23)

* Two registered studies for Section 6.9 of version 7 of the base paper, each with its design, an
  offline check and tests (`tests/test_inheritance_passage.py`):
  * `experiments/inheritance`: what a successor must keep so that an admission still replays
    (read sets, witness sets, gapped replay with and without the skeleton, recomputation from the
    evidence); 47 records, 114 targets, 1,612 single deletions; and the system
    `examples/inheritance/witness`, which executes Counterexample 6;
  * `experiments/passage` with the systems `examples/passage/{direct,snapshot,rhythm}`: a passage
    that needs four members at once, read directly, through a merge of the latest reports, or
    through a merge with a common rhythm, under 31 schedules; and the waiting time in an oracle.
* The four new systems are pinned in `tests/test_records.py`; no earlier record changes.
* `direct` and `snapshot` state in `any_schedule` what holds under every schedule: the reports of the
  members; their passage depends on the schedule by design. `rhythm` holds in full.
* numpy joins the test dependencies, for the waiting-time oracle of `experiments/passage`.

* Milan Škarić and Aleksandar Ivanović (Enon Solutions, Belgrade) join the authors in `CITATION.cff`
  and `.zenodo.json`, in the byline order of the base paper; released versions keep their authors.
* README reference 5 (Facta Universitatis) links the article page; its DOI does not resolve yet.
* The 20 keywords in `CITATION.cff` and `.zenodo.json` lead with ZTES, the OEE calculus, evolutive systems,
  adaptive agents and deterministic replay, and add event sourcing, runtime verification and agentic AI.
* Link the [companion preprint](https://doi.org/10.5281/zenodo.25294588) in the documentation and citation metadata.
  The [16 December 2026 version](https://doi.org/10.5281/zenodo.25294589) fixes the numbering used for cross-references.

* The language reference follows Sections 4.2–4.3 of the companion manuscript
  v10.91 on pattern matching, the scope of certified exclusions and analogy.
  The execution rules and archived releases are unchanged.
* Align the package version in `pyproject.toml` with the 0.1.4 citation metadata.
  `REPRODUCING.md` explains how to identify the pinned code in existing archives.

* Version 0.1.4 is archived on Zenodo as 10.5281/zenodo.25256193 (`CITATION.cff`).
* `docs/service-classes.md` cites the companion paper by its current sections (manuscript v10.90)
  instead of an earlier manuscript.

## 0.1.4 (2026-12-15)

* `docs/map.md`, the same page in both repositories: the four papers, ZTES Minimal and OEE
  Heuristic Agents, and where each thing is; linked from the README. The glossary points to the
  terms of the companion paper in OEE Heuristic Agents.

* Records, results and documentation are licensed under CC BY 4.0 (`LICENSE-DATA.md`); the code stays
  under MIT. Third-party instances and the answers of external services keep their own terms.
* Full and judgments-only replay validate genesis and coordinates before indexing each event
  and keep checking under `python -O`. The verification CLI checks archive continuity and
  accepts optional `--expect-count` and `--expect-tip` values.
* Keep admitted events read-only in memory and disable diskcache eviction on open.
  The coordinator reports a local worker failure once. A standalone worker still raises.
* aco by workers: under load the run sometimes ended with 72 events for 73. The cause is the system,
  not the substrate: `best` reads the tours as they stand, without waiting for all of them, so how
  often it is invoked between two tours decides how many improvements it records (found by clearing
  caches during a run, which slows the workers down). Its `expect` now states what holds under every
  schedule, the last best, as aco-draw already did; a test slows `best` down and checks it. A run by
  workers that does not meet its end now names the differing lineages and keeps its record, which CI
  uploads. A scan of every example under slower random schedules finds no other such case.
* `pytest -m "not slow"`: a fast subset of the tests (`tests/conftest.py`); the full suite and CI run all.
* The CPU stand-in of the GPU service no longer records its wall time (`seconds` is 0.0): a timed
  stand-in gave a record that depended on the speed of the machine, which made
  `test_config[gpu-tour]` fail under load. The pinned digest of gpu-tour changes accordingly.
  Also: `.gitignore` keeps key files out, the workflow uses current actions, package `__all__`,
  two lint fixes, and a note on the names `case_model.py` takes from `planner.py`.
* The language reference is linked to what a user sees. Every message of `check`, the validator and
  τ_root ends with the rule it breaks (`[rule L3-1]`, `ztes/model/rules.py`), and the rules of the
  reference are numbered to match. `.vscode/settings.json` applies the schemas in the editor, with one
  schema per role (`tools/editor_schemas.py`). `docs/constructs.md`, written by
  `tools/constructs_index.py`, lists the systems that use each construct.
* `tests/systems/grammar`: a test system that executes the constructs of the language reference no
  example uses (`select` first and exists, annotated assignment, `for … else`, `:=`); a test checks
  that every construct of the grammar is executed by some system.
* Both forms of a body obey the same language: an expression (of a body, a derived value, a `where`,
  a `key` or a `value`) may not contain `lambda`, `yield` or `await`, nor a name or attribute that
  begins with `_` (`language.expression_problems`, applied by the validator). No example used them.
  The language reference now also states the recorded-form fields an author may write, that the KPI
  abstraction is not listed in `abstractions`, and that methods of values may be called.
* **Language reference** ([`docs/language.md`](docs/language.md)), in two parts. Part I, the ZTES core:
  the semantics (Axiom 0, τ_root, R1, R2, boundary, Theorem K), the system, the specification and the
  body language as a grammar on one page, each with an example, the rules the grammar cannot express
  and who checks them; the same grammars as JSON Schema in `docs/schema/`. Part II, proposed
  constructs for adaptive programs, not part of the core: predicate, pattern and anti-pattern, match,
  analogy and adaptive transformation, with a prescribed structure (`docs/schema/constructs.types.json`)
  and what each criterion must check. `tests/test_language.py` keeps the page, the schemas, the
  examples and the code in agreement.
* `experiments/time_modes.py`: the times of `central` and `workers` on ten examples, 30 repetitions
  each, with medians and ranges; `docs/distribution.md` reports them (the small examples as before,
  the larger ones slower with workers on two cores).
* **Classes of external services** ([`docs/service-classes.md`](docs/service-classes.md)): cloud-native
  HTTP services, FPGA services over HTTP, language models, GPU solvers and quantum processors, each
  with its behaviour, cost profile, what ZTES gives it, strengths, anomalies, status and examples
  (the LLM study linked in oee-heuristic-agents). The two classes not yet implemented have
  hypothetical specifications in `docs/specs` (`tour-check`, `fpga-two-opt`) that the validator
  accepts and a test checks, with example answers computed independently.
* **External services.** A boundary abstraction (§5.2) can be bound to the answer of a service
  outside the substrate: an HTTP (cloud-native) service, an FPGA, a language model, a quantum
  processor or simulator. Its ontology declares `"external": {"service": …, "calls": …}` and has a
  body that computes the input of the service from the horizon; the abstraction service
  (`ztes/service.py`) evaluates it, calls the service and returns the answer as the occurrence, a
  record with the input, its SHA-256, the output, the service and version, the behaviour
  (`deterministic` or `stochastic`), the provenance and an error. τ judges it like any candidate; a
  refused answer leaves no event, as every refused candidate. Replay (R2) re-checks the input
  against the body and re-judges the answer without calling the service; `external.recheck` asks
  deterministic services again. A continued run, a restarted worker or `ZTES_FROM_RECORD` reads
  earlier answers from the payloads of the record. One convention over HTTP (`GET
  /<name>/describe`, `POST /<name>/invoke`, `ztes.external.make_app`) reaches a service on another
  machine (`ZTES_EXTERNAL_<NAME>`). Adapters: `llm` (OpenAI-compatible chat), `emulator`
  (deterministic stand-in for an HTTP service or an FPGA), `quantum` (a small state-vector
  simulator, stochastic or seeded). `ztes/model/validation.py` and `ztes/system/authoring.py` accept
  the field; Z₀, the agenda and the records of every other example are unchanged
  (`tests/test_records.py`). Documentation: `docs/external-services.md`. Tests:
  `tests/test_external.py`.
* **llm-organize: several sets per diagnosis, a memo and modes.** A diagnosis may name `K` sets of
  cities in one answer (by default 1); the repair takes out and puts back each set that this stuck
  tour has not seen yet and keeps the shortest result. A set named again at the same tour is a
  known outcome (`known` in the repair) and is not repaired twice; the request lists only the sets
  tried at this tour. `MODES` (by default empty) names where each diagnosis should look first, the
  next one after each repair. Arms `D6v` and `D6vm` of `live.py`. Tests: `tests/test_llm_organize.py`;
  the pinned record of llm-organize changes (same 48 events, new payload fields).
* **llm-organize: a control without a model.** `random_sets.py` answers every diagnosis with K random
  sets (half drawn at random, half a random stretch of the stuck tour), seeded by the request and the
  name of the run; `live.py --provider random` runs any arm with it, without a key or tokens. The
  difference between an arm with a model and the same arm with this control is what the model adds.
* **Quantum services: design note.** `docs/quantum-services.md` fixes how a processor on a real device
  is to be used as an external service (located calls, a budget of quantum seconds, τ judging every
  decoded sample, replay without the device) and the first example, `examples/quantum-repair` (step 0,
  not yet a system).
* **Quantum processors: the adapter `ibm` and the example `quantum-sat`.** The adapter `quantum`
  (version 2) adds the rotations `rx`, `rz` and `rzn` (exp(−iθπ/2·Z⊗…⊗Z)), angles as rationals of π,
  and up to 16 qubits; the new adapter `ibm` runs the same gate list on an IBM Quantum processor
  through Qiskit Runtime (Sampler, job mode), with the key and the instance read from the
  environment, and records the back end, the job, the depth, the two-qubit gates and the quantum
  seconds. `examples/quantum-sat` samples a ten-variable 3-CNF with one QAOA layer and with a uniform
  control on the same service; every sample is judged clause by clause and a model is admitted only
  when every clause votes for it (the evolutive consensus of the FUEE paper). The seeded-simulator
  record is pinned (15 events); `live.py` runs it on a processor within a budget of quantum seconds
  and replays the record without it. Tests: `tests/test_quantum_sat.py` (the encoding against the
  count of unsatisfied clauses on every assignment, the rotations, agreement with the Qiskit circuit
  when Qiskit is installed). First device run on IBM Marrakesh (Open Plan): QAOA 12 of 1,000 shots
  satisfying against 1 of 1,000 for the control, 3.74 against 5.12 unsatisfied clauses on average;
  the record is archived in `examples/quantum-sat/results` and replays without the processor. Both
  jobs used 0.07 of the 10 RU of the free window.
* **A GPU routing solver: the adapter `gpu` and the example `gpu-tour`.** NVIDIA cuOpt on a Modal T4
  as an external service; one call proposes a tour for every numbering of the cities at once, and
  the criterion judges every tour. Probes: on the twenty instances of the LLM series (precedence
  as pickup and delivery pairs) 18 tours at the proved optimum; on the TSPTW benchmark of
  López-Ibáñez and Blum 37 of 40 instances of 100 customers and 23 of 25 of 150 and 200 at the
  best-known value; six renumbered calls of 5 s in parallel put 22 of 25 hard instances at the
  best known against 17 for one call of 10 s. Pinned with an exact CPU stand-in (13 events).
  `tsplib.py` and `tsplib_bench.py`: the TSPLIB ladder (200 to 13509 cities), coordinates sent and
  the matrix built on the GPU side, TSPLIB's metric checked against tsplib95 and TSPLIB's optimal
  tours before any call (`tests/test_tsplib.py`).
  Results: up to 1817 cities within 1 % of the optimum on a T4, from about 2,300 cities the tour
  unimproved (the limit moves with the GPU: L4 and A100 solve pcb3038); `decompose.py`,
  `tsplib_split.py` and `tsplib_windows.py` split a tour into open paths below the limit and refine it by
  windows kept only if shorter: usa13509 2.81 %, then 2.40 % and 2.23 % above the optimum, every tour
  judged again and every round replayed from the record (`examples/gpu-tour/results`).
* **Batches of circuits and `quantum-sat-scale`.** The adapters `quantum` (version 3) and `ibm`
  (version 2) accept a batch: one call, on a device one job, carries several circuits with the same
  shots, and the options of an `ibm` job may switch on dynamical decoupling and Pauli twirling.
  `examples/quantum-sat-scale` asks how the signal of a processor changes with size: four 3-CNFs of
  10, 12, 14 and 16 variables, QAOA and a uniform control in one job and QAOA with error suppression
  in a second; pinned on the seeded simulator (18 events). The digest of `quantum-sat` changes with
  the version of the adapter `quantum`; its events and values do not. First run on IBM Fez: QAOA
  leaves fewer clauses unsatisfied than the control at every size (it keeps 62 % of the exact
  improvement at 10 variables and 24 % at 16), a model of every instance is admitted, and error
  suppression did not help; archived in `examples/quantum-sat-scale/results`. The two jobs used
  0.10 and 0.07 RU. The plain job repeated on Marrakesh, Kingston and Fez: the signal stays above
  the control everywhere and falls with size on every processor, with a spread between processors
  (0.15 to 0.38 of the exact improvement at 14 and 16 variables) as large as the effect of size.
* **`quantum-sat-core`: a located call.** WalkSAT on a 60-variable 3-CNF, every segment recomputed
  from a generator whose state is in the record; at each stall a core of 12 variables is located
  and reduced, a quantum service samples it with QAOA and a uniform control in one batch, an exact
  enumeration of the core gives its minimum and, when the core cannot satisfy its clauses, a learned
  clause (the disjunction of the boundary literals) that the walk then counts; τ judges every
  proposal and every learned clause against the whole formula. Pinned on the seeded simulator (37
  events, solved at segment 10). On 89 stalls of 20 instances the best of 256 ideal QAOA samples
  reached the core minimum at every stall, the uniform control at 16. `generate.py` reproduces the
  instances of all three quantum examples. First runs on IBM Kingston and Marrakesh, two instances,
  8 stalls: the best QAOA sample reached the exact core minimum at all 8, the uniform control at 4;
  both walks solved their formula; 0.25 RU; archived in `examples/quantum-sat-core/results`.
  The main experiment, 20 instances with cores of 16 and three circuits per stall on Marrakesh,
  Kingston and Fez: at 60 stalls the best sample reached the core minimum for QAOA with one layer at
  34, with two layers at 26, for the uniform control at 1 (McNemar p = 10⁻⁹); about 2 RU. Learned
  clauses inside a core made 8 circuits very large (up to 11,921 two-qubit gates).
* **llm-organize and llm-assist: designs.** `examples/llm-organize/DESIGN.md` gives the design and
  arms and summarises what the study run with it found; the study itself (a series of twenty
  instances, the probes, the analysis that regenerates its tables from the records) is in OEE
  Heuristic Agents, `examples/llm-repair`. `examples/llm-assist/DESIGN.md` gives the pilot. Rows
  for both in `examples/README.md`. `batch.py` expands `$ZTES` and `$STUDY` in the paths of instances.
* **Documentation.** A row for external services in the table "Start here" of the README; the tests of
  external services and of llm-organize in `docs/tests.md`.
* **README as an entrance.** The README opens with one sentence, the flow of execution in one line and
  the table "Start here", and gives a map of the documentation; how the substrate works
  (components, phase 3, carried specifications, atomic append, failures, the agenda, deployment,
  configuration, distribution, KPI, performance, the Python API) and the eight conditions broken one
  at a time move, unchanged, to `docs/substrate.md`. Every document is at most three clicks from the
  README, and `tests/test_docs.py` checks this and that every relative link and heading resolves.
* **The FUEE paper.** The README names the paper in *Facta Universitatis, Series: Electronics and
  Energetics* (2026), where a large part of the calculus is published, with what executes it: k-SAT
  as evolutive consensus in OEE Heuristic Agents, and the number-theoretic transform in
  `goldbach-governed-convolution` (reference 5).
* The example `llm-tour` (outside the ten of Table 8): a language model is asked six times for a
  tour of a small instance with windows and precedence (eight cities; 8 of 5,040 tours feasible);
  each request carries, read from the record, the verdict on the previous answer with its reason and
  the best feasible tour so far. Every answer gets a verdict recomputed from the data, and only
  feasible tours can become the best. `examples/llm-tour/stand_in.py`, an OpenAI-compatible endpoint
  with six answers written by hand and labelled as not a language model, lets it run, and be pinned,
  without a provider; `examples/llm-tour/live.py` runs it with Groq or OpenRouter, replays the
  record without the service and repeats the run from the record.
* The base paper is cited by its preprint on Zenodo, version 6
  (https://doi.org/10.5281/zenodo.24665076), in place of version 4 on Preprints.org, whose DOI is
  not yet active. Section, theorem and table numbers are the same. Changed in the README,
  REPRODUCING, `CITATION.cff`, `.zenodo.json`, the documents in `docs`, the examples and
  experiments indexes and `ztes/__init__.py`.

## 0.1.3 (2026-11-28)

Archived release: https://doi.org/10.5281/zenodo.24634452.

The code of Z₀ and the ten examples of the paper are unchanged: their records are the same, event
for event (`tests/test_records.py`).

**Physics on the record** (`examples/physics/`, outside the ten examples of Table 8;
`absorbing-walk` is described in §6.5)
* The model `path-sums` computes Feynman's sum over paths for a relativistic particle on a lattice:
  a discrete-time quantum walk, the unitary form of Feynman's checkerboard. It is computed slice
  by slice in exact arithmetic, as integer numerators over a common denominator. The record is the
  memo table, and conservation of probability is part of the admission criterion. It adds no
  computational power (§4.5).
* `checkerboard`: the free particle. The record equals the sum over all 2¹⁶ paths and a closed
  form. One amplitude at T = 32 is computed on two light cones, reusing the 17 slices of the first
  question.
* `two-slits`: interference, with a which-path detector as a governed change. The two patterns
  have the same total exactly and differ by the interference term only. The slices before the
  screen serve both experiments.
* `barrier`: tunnelling through a mass barrier for five widths, with the probability beyond the
  barrier exact.
* The model `absorbing-walk`: a quantum walk on four nodes with an absorbing trap, in exact
  arithmetic. A dark state gives the classes of Theorem 4: `bright` attains every goal (𝔒); `dark`
  records a certificate, checked without search, that half of the walk never reaches the trap
  (𝔓, Proposition 14); in `dephasing` a compensation event, admissible only after the certificate,
  carries dephasing and the goals the certificate excluded are reached (§6.5, Corollary 9). Tests
  in `tests/test_absorbing.py`.
* `tests/test_physics.py`, with a Monte Carlo baseline that meets the sign problem. The general
  tests (records, replay modes, configurations, workers) cover every system under `examples/`,
  nested ones included.

**Computability on the record** (`examples/computability/`, outside the ten examples of Table 8; structural
memoization is described in §5.4 and §9.3, factorization patterns in §8.7, Goldbach representations in §8.3)
* The model `halting` executes the modalities of halting, with the evidence for every verdict. Each
  class is stated for the maximal execution of a fixed regime and a named family of goals, of which
  a record is a finite prefix; together the systems show executions in all four classes.
* `machines`: the Busy Beaver champions with 2, 3 and 4 states halt after 6, 21 and 107 steps. A
  cycler and a translated cycler never halt; each has a certificate that the criterion checks
  without search (Proposition 14).
* `collatz`: the numbers 1 … 1,000 reach 1, each by an induction over the record. 5,379 steps are
  recorded instead of 59,542.
* `antihydra`: the recurrence of the six-state machine whose halting is open, 1,000 iterations, no
  verdict.
* `finish-fair`, `finish-unfair`, `finish-unreachable`: tick/finish of §6.2 with a recorded
  scheduler, in classes 𝔗, 𝔚 and 𝔓. The last two carry the same execution payloads and differ in
  the specification of `policy`: the class is a property of the regime.
* `tests/test_halting.py`.
* The model `structural-memoization` (prepared by the co-authors): a transport-damage dispute
  derives a settlement plan, checks it symbolically and publishes it; cold-chain disputes with the
  same reduced funding signature (§5.4, Definition 12) retrieve it through their horizon, bind
  their own evidence and are judged by their own criteria. Eight targets avoid 32 complete plan
  tests. Controls: a contractual exclusion, a stricter certification, a changed planner version
  and an unpublished catalogue. A second system governs a settlement whose fixed cap cannot cover
  the loss and closes the compensation with refunds. The driver `experiment.py` regenerates the
  13 archived records exactly; `tests/test_structural_memoization.py`.
* Its thread, `structural-memoization/thread`: four ordinary systems that share their helpers and
  specifications.
  * `regions`: reuse only within a region of the funding signature and within the precedents that a
    case's policy declares; a control that declares none derives its plan although a matching pattern
    exists; a case above the bound of the rules has no plan.
  * `scaling` and `scaling-pruned`: for k = 2 … 5 tiers a fresh derivation tests 4, 15, 64 and 325
    complete plans (blind planner) or 3, 6, 10 and 15 (pruning planner), and the plan criterion
    checks these counts; a reuse costs one proof in the ontology and one in the criterion.
  * `governed`: a certificate (Proposition 14); a decision of the review board, a separate
    abstraction; a mandate judged by the criterion in force that carries the rules r2 (R1,
    Corollary 9); a pattern of r1 used after the change only by a new proof (revalidation); refunds
    linked to the earlier debits and a closure that needs all of them (§9.3).
  * The history of every abstraction is the same under workers. Each claim of `thread/DESIGN.md` has
    its test in `tests/test_structural_memoization_thread.py`.

* The factorization-patterns experiment publishes a checked residue filter and activates a new
  Fermat search policy under prior authority. Its records show which centers were tested, the
  evidence for each factor and the behavior of a paired control without activation.

* The goldbach-governed-convolution example records every ordered prime pair for a queried sum.
  A governed change restricts one input. Later queries can reuse the unchanged input transform,
  and each result remains verifiable under the rules that produced it.

**Documentation**
* The guide to `examples/computability/` (prepared by the co-authors) leads through experiments E1–E7
  and the four models by the questions they answer, each with an observed result and a command. The
  start of the README is a table of what a reader wants to do and where to begin.
* `REPRODUCING.md` gives the command, the output and the test for the results of §5.4, §6.5, §8.3,
  §8.7 and §9.3, which come from the models added in this version.
* The README says that parts of the code and documentation were prepared with the help of AI
  assistants, and that the authors reviewed every change.
* The sections that listed what a model leaves out are now *Outside this model*, and the version
  is 0.1.3 in `pyproject.toml` and `CITATION.cff`.

**Tooling**
* `python -m ztes run` shows a value longer than 600 characters by its beginning and its length; the
  record keeps it whole, and `explain` shows it. The record display of the ten examples is unchanged.
* The CI runs every system under `examples/`, nested ones included.

## 0.1.2 (2026-11-27)

Archived release: https://doi.org/10.5281/zenodo.24608321.

The code of Z₀, every example and every record are unchanged. What changed is what experiment E7
claims, and the wording of two kinds of claims, to agree with the revised text of the base paper.

**Experiment E7**
* E7 is now *What a finite record shows about Theorem 4*. A terminal record shows class 𝔗 or 𝔓.
  Class 𝔒 of `sqrt2-digits` rests on its specification as well, since no window shows that a
  stream never ends. The search of `goldbach` follows one order of checks, so it is in 𝔓 if
  Goldbach's conjecture holds and in 𝔒 otherwise, and never in 𝔚; its window decides neither case.
  0.1.1 read the four classes from the records and placed `goldbach` in 𝔚, which Definition 6 does
  not support. `experiments/run.py e7` prints what each record shows and what it does not; the test
  is now `test_e7_what_a_finite_record_shows`, with the same checks.

**Documentation**
* Theorem 4 classifies execution outcomes (§6.2), and 𝔒 is the correct infinite execution.
* A claim that every lineage has the same history names the fair schedules of Theorem K, and a
  claim from runs names the schedules tested.

## 0.1.1 (2026-11-26)

Archived release: https://doi.org/10.5281/zenodo.24563789.

The code of Z₀ and every recorded example are unchanged: every record is the same, event for event,
as in 0.1.0 (`tests/test_records.py`). What changed is the classification of one defect, one race
in the coordinator of workers, seven experiments, the references to the paper, and the
documentation.

**The paper**
* The base paper is cited by its new title, *A Calculus of Execution for Interacting Binary
  Relations*, and by version 4 of the preprint (Preprints 2026, 2026081545,
  https://doi.org/10.20944/preprints202608.1545.v4), in the README, `CITATION.cff`, `.zenodo.json`,
  `ztes/__init__.py` and the examples.
* The companion paper, *Observable, Governable, Cooperative: Execution Analytics and Adaptive
  Heuristic Agents in the OEE Calculus* (in preparation), is named in the README and in
  `CITATION.cff`.
* Section, table and corollary numbers follow version 4. The main moves: §6.2 → §6.3 (sources of
  non-progress), §6.3 → §6.4 (diagnosis), §6.4 → §6.5 (governed repair), the taxonomy of
  non-termination is §6.2, §3.1.4 → §3.1.2 (lineage of a specification), §9.5 → §9.4. Tables 1 and 2
  of version 4 are the comparison of approaches and the payment example; Corollary 7 is the location
  of nondeterminism, Corollary 8 the genericity of correct executions, Corollary 9 governed
  restoration.
* `aco` and `aco-draw` are now described in the paper (§8.8, Table 8), and their pages say so.

**The defects**
* Case 3 of `python -m ztes defects` (the random generator kept outside the record) now reports what
  is lost as **S1.2**, not R2. Every stored tour still passes its criterion, so every judgment
  replays and R2 holds; what fails is single-valuedness of the realization, which only the full
  replay finds (§8.8, Table 5). `ztes/defects.py` reads this from the judgments-only replay; the
  test `test_each_of_the_eight_deviations_is_found_by_replay` expects it.

**A tenth example**
* `examples/agent`: an agent whose proposals are judged by ethics, ecology and energy, each an
  abstraction with its own criterion; a task is executed only on the three recorded verdicts. It
  executes the conjunctive system criterion of §9.2 (Definition 14) and the compensation of §9.3:
  silence is not consent, a measured overrun is compensated before the next task is judged, and a
  drought changes the water budget by governance. Its record is pinned in `tests/test_records.py`.

**Workers**
* The coordinator of workers (`ztes/system/workers.py`) now adopts the abstractions brought in by
  carried specifications and checks the reports of the workers on one and the same reading of the
  record. Before, it read the record twice; an event that brought in an abstraction could fall
  between the two readings, and the run was judged terminal before the new abstraction had been
  invoked. The decomposition of experiment E6, which brings in dozens of abstractions, showed it in
  one of three runs; the test `test_e6_short_circuit_fixes_the_verdict_and_waiting_fixes_every_lineage`
  now runs it five times. Records under the agenda are unaffected.

**Experiments**
* `experiments/`: seven experiments on control as interacting relations (loops, the end of a stream,
  recursion, demand and cycles, self-similarity, decomposition by specializing the criterion, the
  four fates of Theorem 4), with `experiments/run.py` and `tests/test_experiments.py`. They add no
  code to the model or to Z₀.

**Documentation**
* `REPRODUCING.md`: every result of the paper that comes from this repository, with its command,
  its output and its test.
* `docs/glossary.md`: the terms of the papers next to those of the repository. In particular, the
  paper calls the local outcome Not Yet *Pending* and keeps Not Yet for the status of a goal.
* `docs/tests.md`: the table of tests, moved out of the README.
* README: a "Start here" table, a paragraph on the two relations, how to read the output, a
  current example of output (16 events with the KPI step).
* `docs/specifications-in-execution.md` describes the mechanism as it is, not as a plan.
* The TSP pages say that city 7 is the eighth city: the software numbers cities, like positions,
  from zero.

## 0.1.0 (2026-11-21)

First archived release (https://doi.org/10.5281/zenodo.24416120). Code as in commit 78153ed.

* Z₀ with Axiom 0, τ_root and the store interface (memory, diskcache, Redis); replay under R2 in
  full and judgments-only modes.
* Nine examples: `sqrt2`, `dedekind-cut`, `payment`, `prime-witnesses`, `factorization`, `tsp`,
  `tsp-bnb`, `aco`, `aco-draw`; each record pinned by its length and digest.
* Eight defective mechanisms for the essential conditions of S1 (`python -m ztes defects`).
* Execution by the agenda (`central`) or by one worker per abstraction (`workers`), chosen in the
  configuration (`docs/distribution.md`).
* Specifications carried by a candidate in phase 3 (`docs/specifications-in-execution.md`).
  Before this, the change was prepared in four steps that keep every record identical: hashes and
  times of every example as a baseline; optimizations one per commit (decoders compiled once,
  filtered index, frozen bindings, judgments-only replay); then the carried specifications; then
  the example of adaptive VNS in oee-heuristic-agents that uses them.
* The optional next-prime criterion of `prime-witnesses`.
