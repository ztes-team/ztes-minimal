# Where the calculus ends and an application begins

The [repository](../README.md) contains one implementation, domain specifications
and checks. Start with a question about a particular invocation. Which inputs may
it use, what content does it produce, who can admit it, and what evidence must
survive? These questions separate the invariant rule from the choices that
determine the meaning of a particular record.

## The core calculus

Sections 3–4.1 of *A Calculus of Execution for Interacting Binary Relations*
define the roles, the S1 structure, Axiom 0 and its iteration. Fix an
invocation i with a live key, the ordered prefix P and its active immutable bindings a.
The following expressions refer to that one invocation.

| Role | Formal obligation | Where to read the implementation |
|---|---|---|
| Context | Resolve the applicable versions and declared inputs at P. | [Bindings](../ztes/model/epistemic.py) and [version lookup](../ztes/substrate/lookups.py) |
| Realization | The partial, single-valued map ω supplies content w when defined. | [Realization](../ztes/model/ontological.py) |
| Admission criterion | τ(P, w) gives a Boolean on the typed domain. | [Judgment](../ztes/model/eschatological.py) |
| Recording | After acceptance, append the coherent logical event Rec(i, P, w) exactly once. | [Local step](../ztes/substrate/z0.py) and [event construction](../ztes/substrate/events.py) |

At a finite observation, Pending means that no completed contribution is
available. The criterion is skipped. A completed contribution can also be
rejected. Neither outcome appends an event for this invocation. Distinct
invocations can produce equal content. A retry retains its live key. Admission
consumes the key and gives the event a position in the record. The
[implementation's naming convention](substrate.md#atomic-append) determines
whether the bound invocation is recoverable from that record.
An admitted change of binding takes effect after its own judgment.

S1 specifies structure. Axiom 0 specifies the transition. R1 and R2 are
requirements whose derivation depends on the hypotheses of Theorem B.
The [implementation guide](substrate.md) explains how Z₀ realizes these
obligations. The file format, predecessor links, execution plan, transport
and worker arrangement belong to this implementation.

## Four questions about a record

| Question | Evidence or additional hypothesis | Limit |
|---|---|---|
| Was the recorded content accepted? | Reconstruct the original invocation, applicable versions and selected inputs. Reapply the criterion. | A positive judgment alone does not show how the content arose. |
| Does the logical event fit that prefix? | Valid also requires equality with Rec. By S1.2 this includes the applicable version references. | Two versions can accept the same content. |
| Would that invocation produce the recorded content? | Check the realization on the given prefix. Axiom 0 additionally requires acceptance and coherent recording. | A later prefix may preserve acceptance but change the realization. |
| Which occurrences supplied the inputs? | Retain source addresses, or sufficient evidence to recover them, for the selected scope. | Equal values can come from different addresses. |

The [replay implementation](../ztes/substrate/replay.py) checks structural evidence
in both modes. Its full mode also re-evaluates internal realizations. See
[the glossary](glossary.md) for the local interface and [the tour](tour.md) for
a trace.

For an extract, distinguish the two closures of Lemma 8 (§6.9). Let B(k)
include the prior evidence needed to resolve bindings, versions, references,
selection parameters and any required merge observations. Include the evidence
needed to reproduce each selector on its original prefix in the corresponding
read set. Close the target position recursively under the chosen dependencies.

- Dτ(k) = B(k) ∪ Rdτ(k) supports checking the judgment on recorded content.
- Dωτ(k) = Dτ(k) ∪ Rdω(k) also supplies realization inputs. Regeneration
  assumes actual internal production at that invocation. Corollary 11 further
  requires the skeleton and the evidence needed by the constructor.

For example, a criterion accepting every integer can still accept the recorded
7 after omission of a source reading needed to produce it. The
[X1 extractor](../experiments/inheritance/inherit.py) traverses both
specifications and selects witnesses for positive existence tests.

## Conditional results

A projection π on a specified family of histories suffices for a target G
precisely when equal projected values give equal answers (§4.3.4).
Then G = g ∘ π on that family. For a partial realization both definedness
and the defined value must agree. To transfer the criterion for all typed w,
hold w fixed in each comparison (Lemma 6). The target, family, bindings
and evidence have to be stated each time.

- [Projection on two histories](../examples/inheritance/witness/PROJECTION.md)
  keeps value 7 and the verdict, but loses the address.
- [Two inspection reports](../examples/inspection/DESIGN.md) use a nonconstant
  grade and both positive and negative judgments. The sufficient view also
  has a missing-input case. For first attempts these five classes are minimal
  for the partial proposal together with the judgment on every supplied grade.
  A defined output recovers the grade, and testing that grade recovers joint
  clearance. Undefinedness identifies the remaining class.
- [Copies and orders](distribution.md) add the store conditions of §5.7.
  Proposition 20 asks whether each retained admission can be generated.
  Theorem W compares named contents and versions of determinate streams under
  the same external data and governing history. Lemma 12 checks an ordering
  of recorded judgments with the constructor condition.
- [X32](../experiments/delay/README.md) tests finite examples and negative controls.
  [X33](../experiments/separate-logs/README.md) counts certificates of proposed
  boundaries in complete ordered logs under the streamwise selectors of §6.9.
  The experiments illustrate hypotheses. The proofs are in the preprint.

## What the domain supplies

The [examples](../examples/README.md) put each domain's assumptions in its
design and specifications. For inspection the grade scale, the supersession
of one report by another and the two-clearance requirement are domain choices.
For a payment the rule for authorizing a request or compensating a withdrawal
belongs to the application. A new domain must supply its own purpose, admissible
inputs, realization, admission test and evidence. If it relies on a system
theorem, state separately why its hypotheses hold.

Use the [authoring guide](writing-a-system.md) for new specifications and
[reproduction instructions](../REPRODUCING.md) for the distinction between
worked examples, finite checks and registered experiments.

## Reusing evidence at a target prefix

Section 5.4 distinguishes a value warranted at its source, the permission to
reuse it at a target, and the judgment at that target. A pattern supplies a
derivation to check. Analogy compares reduced contents while retaining distinct
occurrences. A certified anti-pattern excludes only its covered alternatives.
The [local equations](../experiments/contextual-reuse/formal.md) suffice to
preserve even a rejected proposal and the distinction between rejection and
waiting. The record alone may hide both. These obligations leave Axiom 0 intact.
