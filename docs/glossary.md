# Terms of the papers and of the repository

The [calculus guide](calculus.md) distinguishes the execution rule, its implementation and the
extra assumptions of applications. Here we match the paper's terms to repository names. Some
labels persist because they appear in recorded payloads and command output.

Two papers use this repository:

* **the base paper**: *A Calculus of Execution for Interacting Binary Relations* (Škarić, Ivanović,
  M. Radenković, Prokhorov, Labus, B. Radenković), [Zenodo preprint](https://doi.org/10.5281/zenodo.20474341).
  References to the sections, results and tables of the base paper follow the version 8 manuscript.
* **the companion paper**, [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588),
  is a Zenodo preprint by M. Radenković, S. Prokhorov, A. Labus and B. Radenković. Its examples are in
  OEE Heuristic Agents, which uses this substrate. Its terms (warrant, certificate, anomaly, fresh
  report, the arms Z0–Z5) are in the glossary there ([map](map.md#where-is-what)).

The same terms as a grammar, with the rules they obey, are Layer 1 of the
[language reference](language.md#layer-1-the-semantics-what-every-system-means); the files that
realize them are Layers 2–4 there. Patterns, matches, analogies and adaptive transformations, which
are not terms of the core, are in its [Part II](language.md#part-ii-proposed-constructs-for-adaptive-programs).

## The record and the two relations

| In the base paper | In this repository | In the code |
|---|---|---|
| the record C, the epistemic axis (S1.1) | the record, C | `substrate/store.py`, `model/view.py` |
| an event ⟨coord, payload⟩ (Definition 2, §3.2.5) | an event of kind `genesis`, `spec` or `exec` | `substrate/events.py` |
| the ontology ω, the proposal relation Ont = graph(ω) (§3.2) | the ontology, Sω; its file `ontology.vN.json` | `model/ontological.py` |
| the criterion τ, the admission relation Γτ⁺, the positive extension of a total Boolean predicate on the preceding prefix and the candidate (§3.2, §3.2.3) | the criterion, Sτ; its file `criterion.vN.json` | `model/eschatological.py` |
| an abstraction A_τ = (R, ω, τ) (§3.2.1) | an abstraction: a directory `abstractions/<name>/` | `system/authoring.py` |
| event horizon and selected view (Definitions 10–11, §5.1) | `lookups.horizon` returns the names Lα. EHα(C) contains their events in admission order. Visᵢ(C) = selᵢ(EHα(C)) can retain, for example, only the latest report | `substrate/lookups.py`, `model/epistemic.py` |
| Axiom 0 and the fixed procedure Z₀ (§3.4.1, §3.4.3) | Z₀; phase 3, steps 3a, 3b, 3c | `substrate/z0.py` |
| the root criterion τ_root (§3.2.1) | judges proposed specifications, including those carried by an execution event | `substrate/governance.py` |
| a governing event; R1 (§1.3, §4.2.7, Corollary 3) | a governed change: the plan step `govern`, or specifications carried by a candidate | `substrate/governance.py`, `docs/specifications-in-execution.md` |
| coherent constructor Rec (S1.2) | `coord.n` locates the entry. Recovering a previously bound key also requires a [naming convention or retained identifier](substrate.md#atomic-append) | `substrate/events.py` |
| immutable versions and activation (S1.3) | the preceding prefix determines the active versions. A change applies only after the governing event | `substrate/lookups.py` |
| retained evidence (S1.4) | the payload preserves the tested content | `substrate/events.py` |
| self-certifying record (S1.5) | Valid requires constructor equality and acceptance on the preceding prefix. The predecessor link is one field of this implementation | `substrate/events.py`, `substrate/replay.py` |
| deterministic verification replay, R2 (§4.2.6) | `verify --judgments` resolves active specifications and checks each recorded judgment and coordinate against its original prefix | `substrate/replay.py` |
| full replay | `verify` also recomputes internal content and compares it with the payload. Both modes check recorded boundary evidence | `substrate/replay.py` |
| a boundary abstraction (§5.2) | `"boundary": true`; an occurrence from a declared source | `system/sources.py` |

## The outcome of one invocation

| In the base paper | In this repository | Note |
|---|---|---|
| Completed(w) and τ(C, w) = true | `admitted` | an admission appends a single event |
| Completed(w) and τ(C, w) = false | `false`, counted as F | a completed refusal, possibly protective (§6.3) |
| **Pending** at a finite observation (§§3.2.2, 3.4.1) | **Not Yet**, counted as U | no completed content is available. Z₀ skips the criterion and appends nothing |
| Pending because a required input is missing | H, the `horizon` part of U | the body is skipped |
| Pending after evaluating the body | U − H, the `body` part of U | the body returned no contribution |
| Pending at Terminal_r(C) with no further change possible in the regime (§4.6.5) | `permanent wait` | this status is relative to the run and regime |
| semantic **Not Yet**: a goal absent from the prefix and reachable in some extension (Definition 6, §4.4.8) | not computed by the substrate | in oee-heuristic-agents, `vns-tw` uses Not Yet in this sense for a premature city |

At a finite observation, Pending leaves open whether realization eventually completes. The trace
uses `⊥` for missing output at this step. It does not decide mathematical undefinedness.
The KPI of `tsp` retains the label `tour_not_yet`. Read that counter as Pending.

## Execution, order and termination

| In the base paper | In this repository | Note |
|---|---|---|
| Axiom 0 does not fix which invocation comes next | the agenda (`central` mode), or a race of workers (`workers` mode) | `system/agenda.py`, `system/workers.py`, `docs/distribution.md` |
| a fixed regime r (§4.4.1) | the specifications active between two governed changes | a governed change starts a new regime |
| Terminal_r(C), no admissible one-step extension (§4.6.5) | `terminal: no abstraction can extend C in this regime` | established for the declared regime and invocation set under the agenda's evaluation assumptions |
| admission limit | `admission_limit` | a bound on the run. Reaching the limit does not establish terminality |
| Lemma 6 (§5.1) | for a fixed invocation and versions, factorization through equal selected views preserves definedness, content when defined and judgment | `Z0._stands` checks a sufficient condition for reuse |
| Theorem K (§5.3) | agreement on named contents and applicable versions of determinate streams | assumes fair execution, stable maps, closure, a common initial configuration, fixed external streams and matching ordered changes under K2. See [distribution](distribution.md) |
| the profile counts n_I, n_A, n_U, n_H, n_F (§8.8) | the `profile` columns I, A, U, H, F | I = A + U + F and 0 ≤ H ≤ U; checked by the criterion of `profile` |

## Terms of the experiments

| Term | Meaning | Where |
|---|---|---|
| positive atom | "an event with this content is in the record": true on a prefix, true on every extension | `experiments/README.md` |
| normal form of a criterion | a criterion that reads other lineages only through positive atoms (and, or, there exists), and its own lineage only for its position and uniqueness | `experiments/README.md`; `docs/writing-a-system.md` |
| justification of a value | the recorded events on which its criterion was true, followed back | experiment E5 |

## Inheritance, passage and order (§6.9, §10.3; the registered studies X1–X3, and X4 in OEE Blockchain)

| In the base paper | In this repository | Where |
|---|---|---|
| dependencies of a position (§6.9) | Dτ covers historical judgment on retained content. Dωτ also includes the inputs of the realization. X1 traverses both specifications | `Layout.reads` in `experiments/inheritance/inherit.py` |
| witness set W for t (Lemma 8) | W contains t and is closed under the chosen dependencies. The least closure is relative to those choices. X1 selects a witness where an existence test has alternatives | `witness(K, t)` in `experiments/inheritance/inherit.py` |
| inherited extract and gapped replay | preserve original positions and replay the selected judgments with their evidence. Full R2 additionally requires recovery of the entire active version vector | X1, `gapped_whole` |
| skeleton sk(K), ordered coordinates and payload commitments (Corollary 11) | X1 uses the predecessor links in the coordinates and a commitment to the last event. Regeneration also requires the constructor inputs and the specified evidence | X1, `examples/inheritance/witness` |
| proposed cut for a historical judgment (Corollary 12) | at most two comparisons per complete stream certify a proposed boundary under the streamwise selectors and latest declarations of §6.9 | [X33](../experiments/separate-logs/README.md) counts these comparisons separately from locating the cuts |
| a merge: an admitted observation of the order of other streams (Principle R) | the abstraction `merge` and its rounds | `examples/passage` |
| a synchronized passage: admitted only on a prefix on which all members are present (Corollary 10) | the abstraction `passage` | X2, `examples/passage` |
| — | a lineage of holders: each passes the record on, losing each payload copy with probability λ; policies P0–P3 | X3, `examples/lineage/chain` |
| — | the outcome Q (activation and judgment) and the historical ground B (activation and the exact prefixes the contract names) of one decision D; a confirmation states the side of one event relative to D | X4, in OEE Blockchain ([map](map.md#repositories)) |

## Records kept in copies (§5.7; the registered study X32)

| In the base paper | In this repository | Where |
|---|---|---|
| distributed record (Definition 15) | address (β, j) belongs to the persistent lineage β. Position `n` and predecessor link belong to a local record | `experiments/delay/copies.py` |
| copy U and local sequence S | U gives prefixes per stream. S is the ordered local input of a particular attempt | `Copy` uses a local store and Z₀ |
| reads V(e) and named selection (Proposition 20) | a named read binds a cut before evaluation. For generation, the realization must also preserve its selection | `Message.reads` and the `snapshot-named` control illustrate the distinction |
| Theorem W | stable maps yield agreement on named content and versions under the stated hypotheses. W1 also asks for one complete record at an address | [Local tests and retained writes](distribution.md#local-tests-and-retained-writes) |
| writing without agreement (Corollary 15) | all successful proposals for one position of a determinate lineage have the same distributed value: the position, the named content and the applicable versions. A plain write suffices, and the workers need no agreement protocol. The reads are evidence that travels with the value | `content` and `Message.reads` in `experiments/delay/copies.py` |
| objection and precedence (Lemma 12) | an earlier objection defeats version applicability or criterion acceptance. Sufficiency needs the joint hypothesis, including constructor equality | `Set.relation` in `experiments/delay/order.py` |
| account policies | `withdrawal-account`, `withdrawal-agreement`, `withdrawal-compensation` | `experiments/delay/systems` |
| replacement on a fresh lineage (Corollary 13) | `account_2` of `withdrawal-successor`. Compensation follows admission of both distinct withdrawals | [X32](../experiments/delay/README.md) |

## The classes of execution outcomes (Theorem 4, §6.2) in a run

Theorem 4 classifies whole executions relative to the goals of a task. A run of the substrate is
finite, so it shows a finite prefix of an execution, and the classes appear as follows.

| Class | In the base paper | How it appears here |
|---|---|---|
| 𝔗 | terminating solution | the run is terminal and every goal stated in `"expect"` holds |
| 𝔒 | correct infinite execution (ontological infinity): infinite, and every goal is reached at a finite prefix | an ontology that never refuses, such as the bisection of √2 (§8.2). `sqrt2` executes a finite prefix of it: criterion v2 stops the refinement at width 1/64; `experiments/e7-fates/sqrt2-digits`: a stream of digits whose goal is reached at C^16 |
| 𝔓 | pathological non-progress: a goal has status False at some prefix | `dedekind-cut` with ontology v1 of `intervals` waits on `bound` although the criterion already names `bounds`. Version 2 corrects the realization’s binding (Corollary 9, §8.5). In `experiments/e4-demand/cycle` a circular recursion ends quiescent with no value |
| 𝔚 | perpetual Not Yet: no False, and some goal never reached | needs a branch that keeps the goal reachable and is never taken, as the infinite run of tick events in §6.2; no finite run shows it. A single order of checks is never in 𝔚: `experiments/e7-fates/goldbach` is in 𝔓 if Goldbach's conjecture holds and in 𝔒 otherwise |

## Tags in the code and in the specifications

| Tag | Meaning |
|---|---|
| `[C]` | the epistemic axis: the record, what is read from it, how it is written |
| `[ω]` | the ontological axis: Sω, realization, ⊥ |
| `[τ]` | the eschatological axis: Sτ, the judgment, exactly one Boolean |
| `[Z₀]` | Z₀, the fixed admission procedure of the zero-tier execution substrate: Axiom 0, τ_root, the only writer to C |
| `[A0]` | one application of Axiom 0: steps 3a, 3b, 3c |
| `[S1.k]`, `[R1]`, `[R2]` | the conditions of S1 and the requirements they secure (§3.3, §4.2) |

## Positions

The software numbers positions in the record from zero; the base paper numbers them from one
(§4.1.2). Position k in the output of `run`, `explain` and `verify` is position k + 1 in the
notation of the paper.
