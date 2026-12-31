# A tour of the package

Follow one admission, locate its implementation, compare the domain examples and examine
the controls for defective records. [The calculus guide](calculus.md) identifies the core rule
and the assumptions added in each application. Section numbers follow version 8 of the base
paper. The [glossary](glossary.md) explains the command output, and the
[reproduction guide](../REPRODUCING.md) gives the experimental procedures.

Start the tour with the following commands.

```bash
pip install -r requirements.txt
python -m ztes run examples/sqrt2 --trace
```

## 1. One invocation of Axiom 0

`sqrt2` approximates √2 by bisection. It has two abstractions. `lower` proposes the midpoint of the
current interval when the midpoint is below √2, `upper` when it is above. Each has two
specifications. Their bodies are shown below.

```json
lower/ontology.v1    {"m": "(lower + upper) / 2", "result": "m if m * m < 2 else None"}
lower/criterion.v1   {"result": "w * w < 2 and lower < w < upper"}
```

The ontology supplies a proposal. The criterion independently evaluates the proposed content (D2).
Here the domain specification chooses bisection, the two bounds and the test for each side of √2.
The bindings `lower` and `upper` select the latest admitted values, with defaults 1 and 2.

**Phases 1 and 2** submit the four specifications to the root criterion. The resulting prefix C
contains the genesis event and four specification events with immutable addresses.

**Phase 3** applies Axiom 0. The first two attempts give the following trace.

```
C^5   lower   → Not Yet
        binding  lower = 1
        binding  upper = 2
        m = 3/2
        ω = ⊥ (None): Not Yet
C^5   upper   → admitted   ω = 3/2
        binding  lower = 1
        binding  upper = 2
        m = 3/2
        ω = 3/2
        candidate w = 3/2
        τ = True
```

The trace corresponds to the following admission steps.

| Step | In the paper | Here |
|---|---|---|
| Z₀ reads the prefix | Cⁿ, n = 5 | `read(store)`: five events, checked as a chain while they are read |
| Z₀ finds the active versions | active(Cⁿ), S1.3 | the last admitted ontology and criterion of the abstraction |
| 3a, realization | fixed invocation i and active versions a | `lower` tests the midpoint 3/2 on C⁵ and returns no content |
| | Pending | the trace prints `Not Yet`. No criterion is called and no event is appended |
| 3a for `upper` | Completed(w) | on the same C⁵ the ontology of `upper` gives w = 3/2 |
| 3b, judgment | τᵢ,ₐ(Cⁿ, w) | the criterion of `upper` accepts 3/2 |
| 3c, append | e = Rec(i, Cⁿ, w) | one atomic conditional insert at position 5 |

The appended event is

```
coord    n = 5, kind exec, abstraction upper,
         ontology  <address of upper/ontology.v1>,
         criterion <address of upper/criterion.v1>,
         prev      <hash of event 4>
payload  "3/2"
```

The trace uses `⊥` for the absence of a result at this observation. In general a finite
Pending observation leaves eventual completion open. Distinct invocations can also supply
equal content. Each admitted occurrence has its own coordinate.

**Judgment replay (R2).** For event 5, `python -m ztes verify DIR --judgments` uses C⁵,
checks the version references against the specifications active there, checks the coordinate
and judges the recorded 3/2 under the applicable criterion. The predecessor link is one check
on the stored record. Valid (S1.5) requires both the constructor equality and acceptance.

**Full replay.** `python -m ztes verify DIR` also recomputes the internal content and checks
that the ontology returned 3/2. A criterion could accept several values even when the ontology
returns only one. Both modes check recorded boundary evidence without querying the source again.

**A governed change (R1)** is the next thing `sqrt2` does. After two admissions the plan records
`lower/criterion.v2` and `upper/criterion.v2`, which also require the interval to be wider than
1/64. They are admitted under τ_root by the same rule and become events 7 and 8. Every later
judgment uses version 2; events 5 and 6 still name version 1 in their coordinates, so replay
judges them as they were judged. The run ends when `lower` proposes 181/128 and its criterion is
false: the lineage is closed.

## 2. From the paper to the code

| In the paper | In the package | Shown by |
|---|---|---|
| the record C, append-only (S1.1) | `substrate/store.py`: one write, `put_if_absent` | `test_concurrent_substrates_do_not_fork` |
| an event ⟨coord, payload⟩, Rec (S1.2, S1.5) | `substrate/events.py` | `test_tampering_is_detected` |
| immutable versions, active(C) (S1.3) | `substrate/lookups.py` | `test_phase2_requires_phase1` |
| retained evidence (S1.4) | the payload of every event; `substrate/replay.py` | `test_lossy_evidence_fails_on_the_stored_candidate_too` |
| Axiom 0; Z₀ (§3.4.1, §3.4.3) | `substrate/z0.py`: `execute` | `test_plan_runs_and_replays` |
| τ_root; governance inside execution (R1) | `substrate/governance.py` | `test_tau_root_checks_the_api`, `test_refusal_names_the_reason` |
| verification replay (R2), Theorem B | `substrate/replay.py` with `judgments_only=True`. The default mode also checks generation of internal content | `test_every_example_replays` |
| Theorems C, C′ and D, controls for deviations from S1 | `defects.py` | `test_each_of_the_eight_deviations_is_found_by_replay` |
| contextual resolution (D1); ⊥ | `model/ontological.py`, `model/errors.py` | `prime-witnesses`, `aco` |
| separated admission (D2); total Boolean τ | `model/eschatological.py` | `test_factor_criterion_rejects_a_false_certificate` |
| declared horizon and selected view (Definitions 10–11) | `model/epistemic.py` | `test_window_reads_only_the_last_k_qualifying_events` |
| S_ω, S_τ variable, Z₀ fixed (§3.4.4, §9.1.1) | `model/` never imports `substrate/` | `test_model_does_not_import_the_substrate` |
| boundary abstraction (§5.2) | `"boundary": true`; `system/sources.py` | `test_aco_draws_are_recorded_and_replay_never_asks_the_source` |
| recorded merges; scheduling is not fixed by Axiom 0 (§5.3) | `system/agenda.py`, `system/resume.py` | `test_an_interrupted_run_continues_to_the_same_record` |
| Theorem K (§5.3), agreement of named contents and versions for the determinate subsystem under its comparison hypotheses | `system/workers.py` runs workers on one shared record | `test_every_example_under_random_schedules` |
| execution outcomes: the classes of Theorem 4 (§6.2) | the termination report of `agenda.py`: terminal, closed, permanent wait, the admission limit | `test_sqrt2_termination_states` |
| structural non-progress and governed repair (§6.3, §6.5, Corollary 9, §8.5) | the diagnosis in the termination report; a `govern` step | `test_dedekind_cut_repair` |
| execution indicators (§6.4, §8.8) | `system/kpi.py`: `profile`, and a `kpi` abstraction per problem | `test_kpi_profile_records_what_the_record_does_not_keep` |
| distributed realization (§9.1.1) | `service.py`: one service per abstraction | `test_separate_microservice_processes` |

**Separate copies.** The [distribution guide](distribution.md) distinguishes shared-store
workers from X32. On the receiving copies of `snapshot-named` the recorded judgments replay,
but recomputing the internal content can fail. Theorem W compares named streams under additional
assumptions on the maps, the external inputs, governing changes and progress. In X33 the target
is a historical judgment. A proposed cut in a complete stream can be certified by at most two
comparisons under Corollary 12. The cost of finding the cut is a separate question.

## 3. The examples, in order

The [example index](../examples/README.md) groups systems by question. Each domain supplies
its own objects and criteria. None of the domain rules below adds a step to Axiom 0.

1. **`sqrt2`** is the system of stop 1.
2. **`dedekind-cut`** has three streams and a mistake in its design: one ontology reads the wrong
   lineage. The run ends with that abstraction waiting on a lineage nobody writes, the termination
   report says so, and a governed change repairs the realization’s binding. The criterion already names the correct source.
3. **`payment`** admits two transfers with the same payload on different grounds, and refuses a
   third. `python -m ztes explain DIR N` shows the ground of each from the record.
4. **`prime-witnesses`** admits 10 = 5 + 5 and not 3 + 7, because 7 is not yet certified when the
   invocation completes. The relation is multivalued; the record resolves it. Under another
   schedule of the workers 7 can be recorded first, and then 3 + 7 is admitted (§8.3;
   [`distribution.md`](distribution.md)).
5. **`factorization`** illustrates reuse of admitted certificates. The arithmetic checks belong
   to the example. The distinction between recovering a judgment and regenerating its inputs
   applies across domains.
6. **`tsp`** does the same at scale: 448 subproblems are computed for three questions that need
   720, and optimality is checked against recorded subproblems.
7. **`tsp-bnb`** lets recorded bounds prune a search tree, and records the proof of optimality.
8. **`aco`** is a heuristic with no random number in it: the trail is the record, evaporation is a
   window over it, and a quota replaces the draw.
9. **`aco-draw`** is the same colony with real draws, each admitted as a boundary event.
10. **`agent`** answers the question where ethics is in the calculus. An agent proposes tasks;
    ethics, ecology and energy each judge every proposal as an abstraction of its own, and a task is
    executed only on their three recorded verdicts (Definition 14, §9.2). Silence is not consent,
    an overrun measured after a task must be compensated before the next one is judged (§9.3), and
    a drought changes the water budget by governance between two days.

The run summary counts admissions, refusals and Pending observations. It distinguishes missing
required inputs from a body that returned no content. Only admissions extend the record. A KPI
step may record the counts separately in a `profile` event.

## 4. What happens when a condition is left out

```bash
python -m ztes defects
```

This command runs the ant colony on the reference mechanism and eight defective variants
(Table 5). The full verifier detects all eight. The judgment-only verifier detects seven.
In the remaining case an unrecorded source influenced generation, yet each stored tour still
satisfies its criterion. This distinction is essential when relating generation under Axiom 0 to
verification of the retained content under R2.

Table 10 and [the reproduction guide](../REPRODUCING.md#the-contributions-of-table-10)
connect the paper's claims with these examples and controls.

## Where to go next

- to write a system of your own: [`writing-a-system.md`](writing-a-system.md), and
  `python -m ztes new examples/<name> --abstractions a,b`;
- to see what a specification looks like once recorded: `python -m ztes design examples/tsp --full`;
- to run the abstractions as separate processes: the README, "Deployment as separate microservices";
- to interrupt a run and continue it: `python -m ztes run examples/tsp --record DIR`, stop it, and
  run the same command again.
