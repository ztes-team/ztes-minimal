# Order evidence for one admission: design (registered before the first run)

Registered on 24 December 2026, before any result of this study was computed. A later change to the
design is recorded below, under "Changes", with its date and reason.

## 1. The question

A verifier that holds the complete local streams of a record, but not the order between them, may
know that an admission was judged by a given rule and with a given outcome, and still not know on
which history it was judged. The manuscript in preparation *Deterministic Admission and Minimal
Evidence of Event Order for M2M Payments on Blockchains with Evolving Rules* (Marković, Magovčević,
M. Radenković, Labus, B. Radenković; §4.9 and Appendix B.9–B.10) measures, on two unchanged examples of
ZTES Minimal 0.1.5 (https://doi.org/10.5281/zenodo.25577484), how many confirmations of order the
verifier needs for two goals:

- **Q**, the activation in force and the outcome of the judgment;
- **B**, the historical ground: the activation and the exact prefixes of the streams that the
  contract names.

This study repeats those measurements on this repository and registers the manuscript's reported
numbers as its predictions. It also serves the companion paper on migrations and the circle dance:
the passage of a circle dance makes the outcome independent of the schedule, and the study measures
what that independence leaves open about the history the outcome rests on.

The base paper (version 7, https://doi.org/10.5281/zenodo.25579819) is the reference for the
execution model: R2 (§4.2) recomputes every judgment from the whole record; Lemma 8 (§6.9) says which
events a successor must keep. This study assumes the events are kept and complete, and asks only
about their order relative to one invocation.

## 2. Definitions (fixed before the run)

- **D** is one invocation of a fixed abstraction with a fixed candidate: the decision. **V** is the
  set of surrounding occurrences, each named by its stream and its index in that stream.
- An **order** h is the sequence of invocations of one execution. **J(h)** is the set of
  occurrences of V recorded before D (read from the record: the positions below the length of the
  prefix on which D was judged).
- **ℋ** is the family of orders the verifier considers possible: here, the orders executed by the
  study, which is what the verifier knows of the schedule.
- **Z ⊆ V** are the occurrences the verifier may ask about. A confirmation of x ∈ Z states the true
  side of x relative to D in the actual order h₀. A set S ⊆ Z is **sufficient** for a goal T if every
  h ∈ ℋ that agrees with h₀ on the sides of all x ∈ S has T(h) = T(h₀). **c_T** is the size of a
  smallest sufficient set (each confirmation costs 1).
- Q(h) = (activation before D, outcome of D); B(h) = (activation, J(h) ∩ R), where R is the set of
  occurrences of the streams the contract names.
- a = c_Q, b = c_B, d = c_B on ℋ_Q = {h ∈ ℋ : Q(h) = Q(h₀)}. For a smallest sufficient set S for Q,
  r(S) is the least number of further confirmations that make S sufficient for B, and
  K(S) = a + r(S). Γ is the set of smallest sufficient sets for Q; K_min and K_max are the least and
  the greatest K(S) over S ∈ Γ.
- Costs are computed by exhaustive search over all subsets of Z, by increasing size.

## 3. Part P: the second transfer between the same accounts (`examples/payment`)

Three requests R₁, R₂, R₃ of 50 from a to b; their checks F₁, F₂, F₃ (the first passes, the others
fail); T, the first transfer; O, the authorized override for the second request; D, the invocation of
`transfer` for the second request. The orders are the linear extensions of the transitive closure of

    R₁ < R₂ < R₃,   F₁ < F₂ < F₃,   Rᵢ < Fᵢ (i = 1, 2, 3),   F₁ < T < D,   F₂ < O,   F₂ < D.

Each order is executed on a new record after phases 1 and 2, by a phase-3 step that invokes the
abstractions in that order (one invocation each, D once), and the whole record is verified (R2).
The contract for B names every stream that `transfer` reads, so R = V = Z (all eight occurrences).
The activation does not change, so Q is the outcome of D.

Registered predictions (manuscript §4.9.1, Table 15):

- **P1** There are 168 linear extensions, by a stepwise construction and by filtering all
  permutations, and the two agree.
- **P2** In every execution the eight surrounding invocations are admitted with the same payloads per
  stream, D is judged on the same candidate, R2 verifies every record, and the record has 18 events
  when D is admitted and 17 when it is refused.
- **P3** D is admitted exactly when O precedes D: 100 admitted, 68 refused.
- **P4** The six intersections J and their executions: D < R₃ with O before / after D: 7 / 15;
  R₃ < D < F₃: 30 / 32; F₃ < D: 63 / 21.
- **P5** For every intersection {O} is the only smallest sufficient set for Q (a = 1); the only
  smallest sufficient set for B is {O, R₃}, {O, R₃, F₃}, {O, F₃} for the three positions (b = 2, 3, 2);
  d = r({O}) = b − 1 and K({O}) = b.
- **P6** Visibility controls. Revealing only the size of the record (18 or 17) gives a = 0 and
  b = 1, 2, 1 for the three positions; revealing also the number of surrounding occurrences before D
  gives b = 0.

## 4. Part S: a scheduling rule that cheapens only the direct proof (`examples/payment`)

The verifier also knows a rule of the scheduler, checked on the prefix before D:
R₃ < D < F₃ ⇒ O < D. Registered predictions (manuscript §4.9.3, Table 16):

- **S1** The rule excludes exactly the 32 refused orders with R₃ < D < F₃. Generated independently
  (the condition checked before each invocation of D), the allowed orders are the remaining 136, in
  five intersections; executed, 100 are admitted and 36 refused, each with the same local streams,
  candidate and outcome as the same order in Part P.
- **S2** The same 23 relations between pairs of invocations hold in all 168 orders and in all 136, so
  the family of Part S is not the set of linear extensions of any partial order.
- **S3** For the 30 admitted orders with R₃ < D < F₃: (a, b, d) = (1, 2, 2), {O} is the only smallest
  sufficient set for Q, {R₃, F₃} the only one for B, r({O}) = 2 and K_min = K_max = 3 = 2b − 1. For
  the other 106 orders K_min = K_max = b.

## 5. Part F: where no first proof avoids the excess (manuscript §4.9.4, Proposition 10, Table 21)

All orders with the same intersection answer every confirmation alike, so the cost depends only on
which of the six intersections of Part P are possible. Over the 63 nonempty subfamilies of the six
intersections and each actual intersection in a subfamily (192 pairs):

- **F1** K_min > b exactly when the subfamily contains the four intersections with D < R₃ or F₃ < D
  and exactly one with R₃ < D < F₃, which is the actual one: 2 pairs, each with (a, b, d) = (1, 2, 2)
  and K_min = K_max = 3.
- **F2** K_max > b in 46 pairs. By the number of intersections (1 to 6) the pairs without excess /
  with an excess that depends on the choice / with an excess under every choice are
  6/0/0, 30/0/0, 40/20/0, 40/20/0, 24/4/2, 6/0/0.
- **F3** Restoring to the family of Part S any one of the 32 excluded orders, separately, gives b = 3
  and K = 3 for the 30 admitted orders with R₃ < D < F₃, in all 32 cases.

## 6. Part N: ten prefixes with the same first complete round (`examples/passage/snapshot`)

Four members report presence and the merge records a round after each four reports (twelve rounds,
M₁ to M₁₂), as in the run of the agenda. The surrounding invocations keep the order of that run; D,
the one invocation of `passage`, is placed immediately after one of M₃ … M₁₂ (10 orders), and, as a
control, immediately after each member report between M₃ and M₁₂ (36 further orders, 46 in all).
The contract for B names the merge stream (R = Z = {M₁, …, M₁₂}). Registered predictions
(manuscript §4.9.2):

- **N1** In all 46 executions the member streams and the twelve rounds are the same, the activation,
  the candidate and the positive outcome of D are the same, and R2 verifies every record.
- **N2** The first complete round is the third.
- **N3** The empty set is sufficient for Q (a = 0).
- **N4** There are ten distinct merge prefixes, in the family of 10 and in that of 46. For each,
  b = d = r(∅) = K(∅) = 1 when D follows M₃ or M₁₂, and 2 when it follows M₄ … M₁₁.

## 7. What counts as a result

Each prediction is true or false as stated; there is no tolerance. A false prediction is reported as
it is, with the case that makes it false. The study runs on the main line of this repository after
version 0.1.5; since that release `ztes/` changed only in a docstring, and `examples/payment` and
`examples/passage` not at all.

## Changes

None.
