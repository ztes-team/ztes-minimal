# ZTES: a minimal Zero Tier Execution Substrate for the OEE calculus

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24416119.svg)](https://doi.org/10.5281/zenodo.24416119)

**ZTES executes the OEE calculus of execution: a problem written as binary relations runs as
abstractions that propose and admit steps in one append-only record, and every run can be checked
again from that record alone.**

```
problem → binary relations → abstractions: ω proposes, τ admits → one record C → replay (R2)
                                   a change of rules is an admitted event too (R1)
```

> **The substrate and its applications.** This repository is the substrate: Axiom 0, the record, R1
> and R2, with the guided tour, the glossary, the language reference and the examples of the base
> paper. The applications of the calculus are in repositories named `oee-<domain>`: **OEE Heuristic
> Agents** holds the heuristic systems and the experiments of the companion paper, which run on this
> substrate at a pinned revision; **OEE History and Creation** holds Seobe, the executable instance
> of the ontology paper; **OEE Evolutive Consensus** holds the executable supplement of the FUEE paper
> and its registered studies X5–X17 and X19–X21; **OEE Blockchain** holds the studies of event order,
> among them X4, the executions on Hyperledger Fabric and the designs for a partner and an auditor.
> The [map](docs/map.md#repositories) links them.

**The calculus and an application.** [Where the calculus ends and an application begins](docs/calculus.md)
maps the roles of §§3–4.1 to the code. R1 and R2 are proved under stated assumptions. A system
supplies its own relations, goals, evidence and criteria, as the [examples](examples/README.md) do, and the
[guide to the experiments](experiments/README.md) names the hypotheses that each study tests.

**Two small examples to begin with.** [Two equal readings](examples/inheritance/witness/PROJECTION.md) give
the same verdict and have different sources. [Two inspection reports](examples/inspection/DESIGN.md) separate the
proposed grade, the verdict and the addresses of the sources. Their [extension](experiments/inspection-evolution/README.md)
asks what must be kept when the criterion changes, and the [study of reuse](experiments/contextual-reuse/README.md)
asks which changes of a computation leave the record as it was.

## Start here

| What would you like to do? | Where to start |
|---|---|
| See how the papers and the repositories fit together | [Map](docs/map.md) |
| See one step from proposal to admission | [Guided tour](docs/tour.md) |
| Run the examples of the paper | [Examples in reading order](examples/README.md) |
| Check a result of the paper | [Commands, expected results and tests](REPRODUCING.md) |
| Write your own system | [Specification guide](docs/writing-a-system.md) · [Language reference](docs/language.md) (the grammar on one page) |
| See how the substrate works inside | [The substrate](docs/substrate.md) |
| Explore reuse, pruning, changes of rules and halting | [Computability guide](examples/computability/README.md) · [Experiments E1–E7](experiments/README.md) · [Physics models](examples/physics/README.md) |
| Read the registered studies: inheritance, passage, a lineage of successors, the authority over a criterion and its spectral reading, records kept in copies that lag, and replay from separate logs | [Registered studies X1–X3, X18, X22, X32 and X33](experiments/README.md#registered-studies) |
| Call an outside service, such as a language model | [External services](docs/external-services.md) · [classes of services](docs/service-classes.md) · [quantum processors](docs/quantum-services.md) |
| Read the papers behind it | [The base paper, the FUEE journal paper and the companion paper](#the-papers) |
| Look up a term or a change | [Glossary](docs/glossary.md) · [Changelog](CHANGELOG.md) · [Tests](docs/tests.md) |
| Go to the applications of the calculus | [Map of the repositories](docs/map.md#repositories): **OEE Heuristic Agents** (cooperative VNS, clause learning, agents that start from zero, prespecified experiments), **OEE History and Creation** (Seobe, with offline checks of Tables 4 and 5 of the ontology paper), **OEE Evolutive Consensus** (the claims of the FUEE paper and its registered studies) and **OEE Blockchain** (the evidence of event order) |

## Theory in brief

**Binary relations as the starting point.** A relation R ⊆ X × Y says which pairs belong together.
It does not say how a pair is produced, on what grounds it was accepted, or how that acceptance can
be checked later. The calculus adds exactly this, without changing what R is (§1, §4.3).

**Two relations.** Executing R needs two more answers: what is proposed next from the record, and
whether it counts. The lifting gives each its own relation over the same record. The ontology
proposes; the criterion, a Boolean predicate on the preceding prefix and the completed candidate,
admits. The criterion never reads the event it authorizes, so no admission depends on itself
(§3.2).

**Scope.** Set theory and number theory can be formalized in the calculus of binary relations [1],
and higher-arity relations reduce to binary incidence relations (§2.1). Most problems of mathematics
and of the formally grounded sciences can therefore be stated as interacting binary relations and
executed by this model, within S1. Execution adds verifiable steps and finite witnesses, not proofs
of universal statements (§8.3).

**Lifting.** A relation is lifted into an abstraction with three components:

| Component | Name in the paper | Role |
|---|---|---|
| the shared record C | epistemic axis | append-only history of admitted events; the context of every step |
| the ontology Sω | ontological axis, ω | proposes a candidate y from the context; partial: may be undefined (⊥) |
| the criterion Sτ | eschatological axis, τ | judges a completed candidate; total and Boolean |

**One rule of execution: Axiom 0, applied by Z₀.** Z₀ is the fixed, domain-independent procedure below
every abstraction (§3.4.1). For a bound invocation on the ordered prefix Cⁿ it applies Axiom 0.
At a finite observation, `Not Yet` (Pending) means that no completed contribution is available.
This observation leaves open whether the realization will eventually return. The criterion
is evaluated only for completed content w. If it accepts, Z₀ records the occurrence
⟨coordinate, w⟩ and obtains Cⁿ⁺¹. Iteration is **eschatological induction**
(§§3.4 and 4.1.3). See the [glossary](docs/glossary.md).

**Two ideas.**
* **D1, contextual resolution.** A relation may allow many y for one x. The substrate never chooses
  among them: the record resolves the ontology to at most one candidate (§3.2.2).
* **D2, separated admission.** The criterion is an independent object, specified and versioned
  separately from the ontology. It evaluates the submitted content on the same prefix (§3.2).

**Architecture and requirements.** S1 gives the record, the typed roles, the coherent
constructor, immutable versions, activation rules, retained evidence and the Valid condition.
Under the effectiveness and resolution assumptions of Theorem B, Axiom 0 on S1 yields

* **R1**: governance follows the same rule as execution. A change of authority is admitted under the
  preceding authority and takes effect after its event;
* **R2**: the invocation, the applicable versions and the tested content are recoverable at the original
  prefix, so the verifier can repeat the judgment.

The minimality result concerns the comparison class in §4.2.1. Removing a safeguard permits
a counterexample to the joint guarantee. The implementation also offers a full verifier
that checks how each internal contribution was generated.

**Termination.** A system is terminal when no abstraction can extend the record (§4.6.5). Each
abstraction then is either **closed** (it has a candidate, but the criterion refuses it) or in
**permanent wait** (Not Yet, and nothing it reads can still change). Theorem 4 (§6.2) classifies
whole executions relative to the goals of a task; the glossary shows how its classes appear in a
run.

## Method: from a problem to an execution

Step 0 is the design, which `DESIGN.md` records; steps 1–3 are the phases of a run.

| Step | What you do | What the substrate does | Where |
|---|---|---|---|
| **0a. Decompose** | Write the problem as binary relations R ⊆ X × Y. | – | `DESIGN.md` |
| **0b. Lift** | For each relation write two short JSON specifications: a criterion (what may be admitted) and an ontology (how a candidate is obtained from the record). X is read from the record through declared bindings; Y is the payload. Shared types, constants and bindings are declared once. | expands them into complete specifications; `check`: well-formedness, declared names, admissibility under τ_root | `abstractions/` |
| **0c. Plan** | List the abstractions, the plan, and the expected end in `system.json`. | – | `system.json` |
| **1. Criteria** | – | records every criterion as an event, admitted under τ_root; no evaluation | `Z0.admit_criterion` |
| **2. Ontologies** | – | binds every ontology to its admitted criterion and records it; no evaluation | `Z0.admit_ontology` |
| **3. Execute** | – | applies Axiom 0 to the abstractions on an agenda until the system is terminal | `Z0.execute`, `System.run` |
| **Change** | Write a new version and add a `govern` step. | records it as an event; the changed abstraction runs again | plan step `govern` |
| **Verify** | – | rechecks recorded judgments (R2) and, in full mode, internal realizations. The expected end is a separate check | `substrate/replay.py`, `check_expect` |

How the substrate realizes this is in [`docs/substrate.md`](docs/substrate.md). How to write a system, with the full reference of the JSON
files, is in [`docs/writing-a-system.md`](docs/writing-a-system.md); the examples are described
separately in [`examples/README.md`](examples/README.md).

## Quick start

```bash
pip install -r requirements.txt        # or: pip install -e ".[test]"  (Python 3.12 or later)
python -m ztes new    my-system --abstractions a,b      # the skeleton of a new system
python -m ztes check  examples/sqrt2                    # static check, nothing is executed
python -m ztes design examples/sqrt2 [--full]           # the abstractions; --full: expanded specifications
python -m ztes run    examples/sqrt2                    # execute, show the record, verify (R2), compare with expect
python -m ztes run    examples/sqrt2 --trace            # also show bindings and intermediate values
python -m ztes run    examples/sqrt2 --metrics [FILE]   # the latest execution indicators (KPI); FILE: also as JSON
python -m ztes run    examples/sqrt2 --record DIR       # keep the record, e.g. to archive it
python -m ztes verify DIR                               # replay an existing record
python -m ztes verify DIR --expect-count N --expect-tip HASH  # check the published extent too
python -m ztes explain DIR 5                            # why event 5 is in the record
python -m ztes run    examples/sqrt2 --http             # each abstraction as an HTTP microservice (threads)
python -m ztes run    examples/sqrt2 --redis URL        # distributed record (Redis)
python -m pytest -q
```

Without `--record`, `run` keeps the record in a new temporary directory and prints its path
(`record: …`); delete it when it is no longer needed. `requirements-lock.txt` lists the versions of
the packages with which the tests passed for this release (Python 3.13, Linux):
`pip install -r requirements-lock.txt` reproduces that environment.

The second phase 3 and the end of `python -m ztes run examples/sqrt2` (addresses shortened):

```
Phase 3  execution (Axiom 0)
   C^9   lower        → admitted   ω = 11/8
   C^10  upper        → admitted   ω = 23/16
   C^11  lower        → admitted   ω = 45/32
   C^12  upper        → admitted   ω = 91/64
   C^13  lower        → false   ω = 181/128
   C^13  upper        → Not Yet
   terminal: no abstraction can extend C in this regime
     lower        closed: ω = 181/128, τ false
     upper        permanent wait (Not Yet): its horizon is quiescent
-- execution indicators, once, at the end
KPI  execution indicators, on demand
   profile/criterion.v1   admitted
   profile/ontology.v1    admitted
   C^15  profile      → admitted

   n  kind    abstraction  value
   0  genesis
   1  spec    lower        criterion v1   addr f6f41984a93f9687…
   2  spec    upper        criterion v1   addr e094cd05d22fc647…
   3  spec    lower        ontology v1   addr 6dc5f80b0d7a82fc…
   4  spec    upper        ontology v1   addr 42edebeb0e6c4ed7…
   5  exec    upper        3/2   ≈ 1.500000
   6  exec    lower        5/4   ≈ 1.250000
   7  spec    lower        criterion v2   addr f506fd1339cc692a…
   8  spec    upper        criterion v2   addr 59cb0614e861458b…
   9  exec    lower        11/8   ≈ 1.375000
  10  exec    upper        23/16   ≈ 1.437500
  11  exec    lower        45/32   ≈ 1.406250
  12  exec    upper        91/64   ≈ 1.421875
  13  spec    profile      criterion v1   addr 2ebcbbe822691b34…
  14  spec    profile      ontology v1   addr e300202440294549…
  15  exec    profile      [{"abstraction": "lower", "I": 5, "A": 3, "U": 1, "H": 0, "F": 1}, …]

Summary  16 events: 8 specifications, 7 admitted results
   abstraction     invoked  admitted  horizon  body  τ false   end, and the last admitted value
   lower                 5         3        0     1        1   closed (τ false); 45/32
   upper                 5         3        0     2        0   waits (Not Yet); 91/64

R2  replay of 16 events: OK

Expect  OK
```

### How to read the output

* **`n`** is the position of the event in the record C, numbered from zero; position k here is
  position k + 1 in the notation of the paper (§4.1.2).
* **`kind`**: `genesis` opens the record; `spec` records a specification (criterion or ontology,
  with its version and the address of its content); `exec` records an admitted result of phase 3,
  and `value` is its payload.
* **Phase 3 lines** such as `C^13  lower  → false  ω = 181/128` give the prefix on which an
  invocation was judged and its outcome: `admitted`, `false` (a completed candidate, refused), or
  `Not Yet` (no completed candidate: Pending in the paper; nothing is appended).
* **`terminal`** means that no abstraction can extend C in this regime (Terminal_r(C), §4.6.5). Each
  abstraction then is `closed` (its last candidate was refused) or in `permanent wait`; `waits on
  external [...]` names a lineage that nothing in the system writes.
* **The KPI step** at the end records the profile: for each abstraction I invocations, A admitted,
  U Not Yet (of which H stopped before the body ran), F false. It enters C as three events (two
  specifications and the profile), which is why the record has 16 events and not 13.
* **`Summary`** repeats the profile per abstraction, with how each ended and its last admitted value.
* **`R2  replay of 16 events: OK`**: the whole record was re-derived and re-judged from the empty
  prefix. **`Expect  OK`**: the end stated in `system.json` holds.

## Documentation

| Document | What it gives |
|---|---|
| [docs/map.md](docs/map.md) | the papers and the repositories, with the links between them |
| [docs/tour.md](docs/tour.md) | a guided walk: one invocation, the paper mapped to the code, the examples, the defects |
| [docs/substrate.md](docs/substrate.md) | how the substrate works: Z₀, the record, configuration, distribution, KPI, performance, API, the eight conditions |
| [docs/writing-a-system.md](docs/writing-a-system.md) | how to write a system; the reference of the JSON files |
| [docs/language.md](docs/language.md) | the grammar of the specifications on one page |
| [docs/constructs.md](docs/constructs.md) | every construct of the language with the systems that use it |
| [docs/specifications-in-execution.md](docs/specifications-in-execution.md) | specifications carried by a candidate: design and mechanism |
| [docs/distribution.md](docs/distribution.md) | local or distributed execution as an option of the configuration; a record kept only in copies |
| [docs/external-services.md](docs/external-services.md) | external services as boundary abstractions; replay without the service |
| [docs/service-classes.md](docs/service-classes.md) | five classes of external services (cloud-native, FPGA, language models, GPU solvers, quantum processors): behaviour, cost, strengths, anomalies, examples, and hypothetical specifications in `docs/specs` |
| [docs/quantum-services.md](docs/quantum-services.md) | a quantum processor as an external service: access, budget, the examples `quantum-sat` and `quantum-repair` |
| [docs/glossary.md](docs/glossary.md) | the terms of the papers next to those of the repository |
| [docs/tests.md](docs/tests.md) | the main tests and what each shows |
| [examples/README.md](examples/README.md) | every example, in reading order |
| [experiments/README.md](experiments/README.md) | the experiments E1–E7 and the registered studies X1–X3, X18, X22, X32 and X33: questions, results, controls |
| [REPRODUCING.md](REPRODUCING.md) · [CHANGELOG.md](CHANGELOG.md) | every result of the paper with its command and test; what changed between versions |

## The papers

This repository is the executable supplement of two papers and a minimal realization of the Zero
Tier Execution Substrate published in *Systems* [3], from which it takes its name; the execution
model is independent of infrastructure, and this is one possible implementation of it, small on
purpose: it shows the ideas of the paper, not every case.

* **The base paper** [2]: *A Calculus of Execution for Interacting Binary Relations* (Škarić,
  Ivanović, M. Radenković, Prokhorov, Labus, B. Radenković), version 8 of the preprint on Zenodo
  (https://doi.org/10.5281/zenodo.25839099). It defines the calculus; its Section 8 and Table 8
  describe the worked examples. Every section, theorem, corollary and table number in this
  repository refers to this version, whose labels from version 7 are unchanged.
* **The companion paper** [4], [*Observable, Governable, Cooperative: A Taxonomy of Heuristic Knowledge in the OEE Calculus*](https://doi.org/10.5281/zenodo.25294588),
  is a Zenodo preprint. It studies the heuristic agents of OEE Heuristic Agents
  ([map](docs/map.md#repositories)), which run on ZTES, and uses the [execution indicators](docs/substrate.md#execution-indicators-kpi-abstractions-above-the-substrate).

The registered studies X1–X3 also serve a third paper in preparation, *An Ontology of History and
Creation for Evolutionary AI Systems*, whose executable instance, Seobe, is in OEE History and
Creation; the order-evidence study it draws on as well, X4, is in OEE Blockchain
([map](docs/map.md#repositories)).

A large part of the calculus is published in a peer-reviewed journal, after the paper in *Systems*:

* **The FUEE paper** [5]: *Evolutive consensus for agentic AI: OEE incompleteness of external
  guardrails and the execution calculus for safe evolutive agents*, *Facta Universitatis, Series:
  Electronics and Energetics* 39(4), 2026 ([the article on the journal's site](https://casopisi.junis.ni.ac.rs/index.php/FUElectEnerg/article/view/14966)).
  Its evolutive consensus, a composite criterion τ = τ₁ ∧ … ∧ τₘ that grows under governance, is
  executed by k-SAT in OEE Heuristic Agents, where every clause is an abstraction (the example
  `ksat`; [map](docs/map.md#repositories)). Its executable supplement is OEE Evolutive Consensus:
  every claim of the paper with its evidence, and the registered studies X5–X17 and X19–X21.
  Its Section 7.5 and Appendix C treat the execution context as a K-dimensional binary tensor
  Φ_K(C), whose spectrum, computed by a sparse K-dimensional FFT, points to candidate patterns
  that replay then confirms. [`goldbach-governed-convolution`](examples/computability/goldbach-governed-convolution/README.md)
  executes a one-dimensional integer variant of such a transform, the number-theoretic transform
  (NTT), with every spectrum an admitted event that governed changes can reuse or invalidate.

## Tests

```bash
python -m pytest -q
```

runs every test of the model, the substrate, the tooling, the examples and the experiments. The main
tests and what each shows are listed in [`docs/tests.md`](docs/tests.md) (model, substrate, tooling, experiments) and in
[`examples/README.md`](examples/README.md#tests-of-the-examples) (examples).
[`REPRODUCING.md`](REPRODUCING.md) names the test behind each result of the paper.

## Repository layout

```
ztes/                  the substrate, independent of any system
  model/               the OEE model: epistemic [C], ontological [ω], eschatological [τ],
                       view, language, types, validation, explain, errors
  substrate/           Z₀ and C: store, events, lookups, governance (τ_root), z0, replay (R2)
  system/              tooling: authoring, system, agenda, resume, checks, report, scaffold, kpi,
                       sources (occurrences for boundary abstractions), workers (one per abstraction)
  defects.py           the eight defective mechanisms of Table 5
  service.py           an abstraction as a microservice (the boundary between Z₀ and the model)
  config.py            ztes.yaml: store, durability, replica, services
  __main__.py          the command line
docs/                  the documents listed under Documentation; schema/: JSON schemas of the
                       specifications; specs/: hypothetical specifications of external services
examples/<name>/       one directory per system: system.json, DESIGN.md, abstractions/, lib.py
examples/physics/      models outside Table 8: path sums and an absorbing walk (§6.5)
examples/computability/  halting, structural memoization, factorization patterns, Goldbach
experiments/e<k>-…/    the experiments E1–E7, run by experiments/run.py
experiments/<study>/   the registered studies X1–X3, X18, X22, X32 and X33: DESIGN.md, README.md, run.py, results/
tests/                 every test; docs/tests.md lists the main ones
tools/                 generators of docs/constructs.md and of the editor schemas
REPRODUCING.md         every result of the paper: command, output, test
requirements-lock.txt  the versions of the packages with which the tests passed
CHANGELOG.md           what changed between versions
ztes.yaml              the configuration, with its defaults
```

## Scope and limits

* The expression evaluator and the rules for function bodies restrict what a body can do, but they
  are not a security sandbox; specifications are trusted input.
* A specification carried by a candidate is code too, executed in the process. τ_root checks it
  against the rules of the language, which are rules of discipline, not of safety. Build carried
  specifications only from trusted sources, or let the criterion of the proposer admit only
  specifications that it names, and never from the answer of an outside service.
* A body should not depend on the iteration order of a `set` of strings, which varies between
  processes: iterate over `sorted(...)` instead, so that replay in another process gives the same
  result.
* Use `verify` on a stopped run. It rejects empty records and missing positions, then reports
  the count and final event hash. Keep the hash independently to detect a lost suffix
  ([reproduction instructions](REPRODUCING.md)). Disk records have automatic eviction disabled.
  Allow space for the entire history and worker notes.
* diskcache is atomic across processes on one machine. Redis gives atomic conditional writes from
  many machines through one primary; `durability: always` and `replicas: k` bound what a failure
  of the primary can lose, but Redis failover is not consensus. A system that must keep every
  admitted event when nodes fail needs the append to go through consensus (for example etcd). This is a choice of realization, not
  a new axiom (§4.7, §9.4).
* A boundary abstraction (§5.2) is supported through an occurrence bound to its invocation: the
  KPI profile, and abstractions with a declared source (`"sources"` in `system.json`; at present
  one kind, a seeded random source), and external services such as a language model
  ([`docs/external-services.md`](docs/external-services.md)). Lineages read from outside the system are reported by
  `check`, and their readers wait.
* Every specification is admitted under τ_root, which checks that the new version is well formed
  and continues its lineage, whether the plan records it from a file or a candidate carries it in
  phase 3. Diagnosis and governing abstractions (§6.5, §8.5) are therefore ordinary abstractions
  whose criteria decide what they may change; none is among the examples here. An abstraction
  brought into being by a carried specification is evaluated in process, also when the others are
  served over HTTP, and a KPI profile already recorded does not count it.
* The verifier re-derives every candidate and then re-judges it, which is more than R2 requires.
  `verify --judgments` (`replay.verify(C, judgments_only=True)`) re-judges the recorded candidates
  without re-deriving them: it checks every judgment, and does not pay again for the ontologies
  (the search of a heuristic, for example). It does not check that a candidate follows from the
  record: of the eight defects it finds seven, and misses the third, whose draws were never
  recorded; there R2 holds and only S1.2 fails. The full replay remains the default.
* Not included: scheduling and abeyance abstractions (§5.2).

## References

1. Tarski, A.; Givant, S. *A Formalization of Set Theory without Variables*. American Mathematical
   Society Colloquium Publications, Vol. 41; American Mathematical Society: Providence, RI, 1987.
   https://doi.org/10.1090/coll/041
2. Škarić, M.; Ivanović, A.; Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. *A Calculus of
   Execution for Interacting Binary Relations*. Preprint, version 8. Zenodo **2026**.
   https://doi.org/10.5281/zenodo.25839099 · [All versions](https://doi.org/10.5281/zenodo.20474341)
3. Ivanović, A.; Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. Zero Tier Execution
   Substrate for Evolutionary Software Systems. *Systems* **2026**, 14, 547.
   https://doi.org/10.3390/systems14050547
4. Radenković, M.; Prokhorov, S.; Labus, A.; Radenković, B. *Observable, Governable, Cooperative:
   A Taxonomy of Heuristic Knowledge in the OEE Calculus*. Preprint. Zenodo **2026**.
   [All versions](https://doi.org/10.5281/zenodo.25294588) · [16 December 2026 version](https://doi.org/10.5281/zenodo.25294589)
5. Radenković, M.; Radosavljević, N.; Labus, A.; Prokhorov, S.; Radenković, B. Evolutive consensus
   for agentic AI: OEE incompleteness of external guardrails and the execution calculus for safe
   evolutive agents. *Facta Universitatis, Series: Electronics and Energetics* **2026**, 39(4),
   723–765. https://casopisi.junis.ni.ac.rs/index.php/FUElectEnerg/article/view/14966

Section, theorem, corollary and table numbers in this repository refer to version 8 of [2], whose
labels from version 7 are unchanged.

## Authorship

The [ZTES team](https://github.com/ztes-team). Parts of the code and documentation were prepared with
the help of AI assistants (Claude, ChatGPT); the team reviewed every proposal before accepting it.

## License

Code: MIT, see [LICENSE](LICENSE). Records, results and documentation: CC BY 4.0, see
[LICENSE-DATA.md](LICENSE-DATA.md), which also lists the third-party inputs and service answers that
keep their own terms.

## Notice

This repository is research software, a supplement to scientific papers. It is provided as is, for
research and teaching, with no warranty that it is correct or fit for any purpose. It is not designed
for use where an error could cause harm; whoever uses it does so at their own risk, and the authors
accept no liability for any use of it.

"Zero-tier execution substrate" (ZTES), in the sense of tierless execution, is the name of a concept of
program execution defined in the paper. It is not a commercial product, and it is not connected with
ZeroTier, Inc. or its VPN and SDN networking products; the authors have no relation to that company.
