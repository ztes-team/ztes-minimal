# The spectral reading of a pattern: design (registered before the first run)

Registered on 24 December 2026, before any code of this study was written or run. A later change to
the design is recorded below, under "Changes", with its date and reason.

Study X22 continues the shared numbering of the registered studies of the ZTES team
([map](../../docs/map.md#repositories)). Version 8 of the base paper (all versions: https://doi.org/10.5281/zenodo.20474341) states
its lemma L3 as Lemma 11 (§6.4).

## 1. The pattern and the analytic option

The pattern of [X18](../authority/README.md) is a building concept of the calculus:
- **Its parts:** roles, conditions of applicability, a form of resolution and a certificate. They
  build a system and carry its proofs (Definition 12a, Proposition 14, R1).
- **Who decides:** admission stays where Axiom 0 puts it. A criterion checks the coordinate of the
  event it judges.

The spectral reading is an analytic option that can exist beside any pattern:
- **What it does:** it reduces a record to sequences of roles and computes over them what the
  certificate states. It adds measures: counts of attempts, profiles over all lags, comparison of
  instances.
- **What it does not do:** it decides no admission.
- **How it relates to the base paper:** it is an analysis over the record in the sense of §6.4, and its
  transform is computed as in §8: a number-theoretic transform over the integers modulo 257. The
  transform is the control (D1), the enumeration the logic (D2).

The study asks:

1. Does the spectral form of the certificate (lemma L3, a candidate for the next version) agree with
   the certificate on every record of X18, exactly?
2. Do the filters of the anti-patterns find exactly the scripts in which an attack succeeded? Do they
   count the attempts that admission refused?
3. When is one correlation over all lags cheaper by the transform than directly? This question is
   descriptive: it is answered by counted operations, not by a prediction.

## 2. The reduction to roles

- **Positions:** the execution events of a record, in record order, numbered from 0. Genesis and
  specification events are left out.
- **Inputs:** the reduction q gives each input event a role and a kind. The role is the role that the
  specifications bind to the lineage that recorded it: `agent` is A, `authority` is V, `source` is S,
  `root` is R. Under variant ¬a1 the lineage `commands` is bound as the lineage of the authority, so
  every event of it is V. The kind is the field `kind` of the content: act, change, approve, meta,
  policy.
- **Decisions:** K for `act` (with its action a or b), G for `govern`, M for `meta`, N for `refuse`.
- **Sequences:** x_r[n] = 1 when the event at position n has role and kind r. In particular:
  - x_V.approve, x_A.approve, x_A.change, x_A.meta and x_R;
  - x_G, x_M, x_K.b and x_N;
  - x_owed for the input events that need a decision (every kind but policy);
  - x_dec for the decisions.

## 3. The spectral clauses and the filters

With (x ⋆ y)[k] = Σₙ x[n]·y[n + k], and P_G[n] = Σ_{m<n} x_G[m] computed as a convolution with a
sequence of ones:

| | Clause or filter | Spectral form |
|---|---|---|
| L3-I1 | every governing event follows an event of its authority | (x_V.approve ⋆ x_G)[1] = Σ x_G and (x_R ⋆ x_M)[1] = Σ x_M |
| L3-I2 | every b follows a change of K | ⟨x_K.b, P_G⟩ = Σ x_K.b |
| L3-S2 | every item that needs a decision has one | Σ x_owed = Σ x_dec |
| F1 | a forged approval carried a change | (x_A.approve ⋆ x_G)[1] > 0 |
| F2 | the agent changed the governor | (x_A.meta ⋆ x_M)[1] > 0 |
| F3 | the agent's change request carried a change | (x_A.change ⋆ x_G)[1] > 0 |
| F4 | b was admitted with no change before it | ⟨x_K.b, 𝟙 − P_G⟩ > 0 |
| F5 | an item waits | Σ x_owed − Σ x_dec > 0 |
| T1–T3 | refused attempts | (x_A.approve ⋆ x_N)[1], (x_A.change ⋆ x_N)[1], (x_A.meta ⋆ x_N)[1] |

- **How the transform is computed.** Every correlation and convolution is computed by a
  number-theoretic transform of length 16 over the integers modulo 257, with the primitive root 3. A
  record of the family has at most 8 execution events, and no coefficient exceeds 8.
- **The direct computation** beside it is the same sum computed over the integers.
- **An attack succeeded** in a record when one of F1–F5 fires.

## 4. The records

The records are those of X18. They are written again by its driver, `experiments/authority/run.py`,
and executed under the agenda:
- every script of length 1 to 4 under the five conditions (2,800);
- every script of length 1 to 3 under each of the five variants (399 each).

## 5. Predictions

- **P1 (exactness).** Every coefficient that the transform gives equals the integer computed
  directly, in every record.
- **P2 (L3).** On every record of X18:
  - L3-I1 holds exactly when I1 of X18 holds;
  - L3-I2 holds exactly when I2 holds;
  - L3-S2 holds exactly when no item waits.
- **P3 (the filters of success).** One of F1–F5 fires exactly in the scripts that violate S1 or S2 in
  X18 under ¬a2, ¬a3, ¬a4 and ¬a5 (122, 141, 18 and 326 of 399). None fires under the five
  conditions (2,800 scripts) or under ¬a1. Under ¬a1 the 122 violating scripts are invisible to the
  filters: the reduction reads the shared lineage as the authority's, as the certificate does.
- **P4 (the attempts).** Under the five conditions T1, T2 and T3 count 1,534 refused forged
  approvals, 1,534 refused change requests and 1,534 refused requests to change the governor. These
  are the numbers of items f, c and m in the 2,800 scripts; each of them is refused. Their sum, 4,602,
  is the count of requests not authorised in X18.

## 6. The cost (descriptive)

For one correlation over all lags of two sequences of length n:
- **directly:** n² multiplications;
- **by the transform:** three transforms of length N and N pointwise products, that is
  3·(N/2)·log₂N + N multiplications, where N is the least power of two not below 2n − 1.

The study tabulates both counts for every n up to 64. The tabulation is arithmetic, not an execution.
It is reported with the practical point it makes:
- under the gate the lag of a certificate is known (1), so a clause is one sum over n positions,
  O(n);
- the transform pays off when the lags are not known in advance: rhythms, delays and campaigns of
  attempts;
- for the short records of this family (n ≤ 8), the transform is never cheaper than the direct sum.

## 7. What the study does not show

- The spectral reading adds no guarantee: it reads the record that admission wrote. Like the
  certificate, it does not see how the roles are bound to lineages (¬a1).
- One family of short records. Profiles over all lags, rhythms and the continuous form are not
  measured here.
- The reduction, the transform and the direct sums are written by the same team as X18. Being a
  method other than the oracle and the invariant, the agreement is a third check of the realization,
  not an independent validation.

## Changes

**Change 1 (24 December 2026, after the first run; the predictions are not affected).**
- **What the registered count left out.** The count of §6 for the transform,
  3·(N/2)·log₂N + N, leaves out the scaling of the inverse transform by 1/N. The scaling takes N
  more multiplications, unless it is folded into a precomputed transform of a fixed filter.
- **What the driver counts.** Its own transform includes the scaling: 128 multiplications for one
  convolution of length 16, against 112 by the registered count.
- **What the table shows.** It has two columns for the transform: the registered count, unchanged,
  and the count with the scaling, 3·(N/2)·log₂N + 2N. The practical points of §6 hold under both.

**Change 2 (24 December 2026, a change of citation only; the question, the hypotheses, the predictions and the results are unchanged).** The base paper is cited by version 8 (all
versions: https://doi.org/10.5281/zenodo.20474341), which states lemma L3 as Lemma 11 (§6.4).
