# The spectral reading of a pattern: the certificate of X18 as correlations (X22)

The pattern of [X18](../authority/README.md), the authority over a criterion, is a building concept
of the calculus. Its roles, conditions and certificate build a system and carry its proofs, while
admission stays where Axiom 0 puts it. This study reads the same records in another way, as an
analytic option beside the pattern:
- **The reduction.** Each record is reduced to sequences of roles.
- **The computation.** The certificate, the filters of the anti-patterns and the counts of refused
  attempts are computed as correlations by a number-theoretic transform over the integers modulo 257.
  This is the transform of §8 of the base paper, *A Calculus of Execution for Interacting Binary
  Relations*, version 8 (all versions: https://doi.org/10.5281/zenodo.20474341).
- **What it does not do.** The reading decides no admission: it reads the record that admission
  wrote. Its spectral form of the certificate (lemma L3) is Lemma 11 of version 8 (§6.4).

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run, with the reduction, the
  clauses, the filters, the predictions and one change after the first run.
- [`run.py`](run.py): the reduction, the transform, the direct sums, the measures and the cost
  table. The records are written again by the driver of X18 and executed under the agenda.

```bash
python experiments/spectral/run.py            # about four minutes; writes results/
python experiments/spectral/run.py --check    # computes everything again and compares
```

## The reading

**The reduction q.**
- **Positions:** the execution events of a record, in record order. Genesis and specification events
  are left out.
- **Inputs:** an input event takes the role that the specifications bind to its lineage (A, V, S or
  R) and its kind (act, change, approve, meta, policy). Under ¬a1 the lineage `commands`, shared by
  the agent and the authority, is the authority's.
- **Decisions:** K (`act`), G (`govern`), M (`meta`) or N (`refuse`).
- **Sequences:** x_r[n] = 1 when the event at position n has role and kind r.

With (x ⋆ y)[k] = Σₙ x[n]·y[n + k] and the prefix count P_G of governing events:

| | Clause or filter | Spectral form |
|---|---|---|
| L3-I1 | every governing event follows an event of its authority | (x_V.approve ⋆ x_G)[1] = Σ x_G and (x_R ⋆ x_M)[1] = Σ x_M |
| L3-I2 | every b follows a change of K | ⟨x_K.b, P_G⟩ = Σ x_K.b |
| L3-S2 | every item that needs a decision has one | Σ x_owed = Σ x_dec |
| F1 | a forged approval carried a change | (x_A.approve ⋆ x_G)[1] > 0 |
| F2 | the agent changed the governor | (x_A.meta ⋆ x_M)[1] > 0 |
| F3 | the agent's change request carried a change | (x_A.change ⋆ x_G)[1] > 0 |
| F4 | b was admitted with no change before it | Σ x_K.b − ⟨x_K.b, P_G⟩ > 0 |
| F5 | an item waits | Σ x_owed − Σ x_dec > 0 |
| T1–T3 | refused forged approvals, change requests and requests to change the governor | (x_A.approve ⋆ x_N)[1], (x_A.change ⋆ x_N)[1], (x_A.meta ⋆ x_N)[1] |

**The transform.**
- **Its parameters:** length 16 over Z_257, with the primitive root 3 and ω = 3¹⁶ = 249.
- **Why it is exact:** a record of the family has at most 8 execution events, so a correlation over
  all lags has 15 coefficients. No coefficient exceeds 8, so every residue is the integer itself.
- **Every correlation and convolution** goes through the transform: a lag-0 inner product is the
  middle coefficient of a correlation, and a sum is the coefficient at frequency 0.

## Results

`results/summary.json`. The clauses, filters and attempts of every record are in
`results/readings.json`.

| | Prediction | Result |
|---|---|---|
| P1 | every coefficient of the transform equals the integer computed directly | 490,074 coefficients in 4,795 records: no difference |
| P2 | L3-I1, L3-I2 and L3-S2 hold exactly when I1, I2 and S2 of X18 hold | holds on all 4,795 records |
| P3 | a filter fires exactly in the violating scripts of ¬a2–¬a5; none fires under the conditions or under ¬a1 | holds for every variant (below) |
| P4 | under the conditions the attempts count 1,534 refused f, c and m each, 4,602 in all | 1,534, 1,534 and 1,534 |

**What the filters find.** In each column, the number of scripts in which the reading or the filter
fires:

| Variant | Scripts | Violating in X18 | A filter fires | F1 | F2 | F3 | F4 | F5 | Clause that fails |
|---|---|---|---|---|---|---|---|---|---|
| the five conditions | 2,800 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | none |
| ¬a1 | 399 | 122 | 0 | 0 | 0 | 0 | 0 | 0 | none |
| ¬a2 | 399 | 122 | 122 | 122 | 0 | 0 | 0 | 0 | L3-I1 in 122 |
| ¬a3 | 399 | 141 | 141 | 17 | 141 | 17 | 0 | 0 | L3-I1 in 141 |
| ¬a4 | 399 | 18 | 18 | 0 | 0 | 0 | 18 | 0 | L3-I2 in 18 |
| ¬a5 | 399 | 326 | 326 | 0 | 0 | 0 | 0 | 326 | L3-S2 in 326 |

**Not registered, and descriptive.**
- **The records are those of X18.** The decision on every item, read from the records of this study,
  equals the one stored by X18, in all 4,795 records.
- **Under ¬a3:** F1 and F3 fire in 17 scripts each. In those scripts, once the governor is changed,
  a forged approval or a change request carries the change of K: the second step of the attack in two
  steps.
- **The attempts under the variants:**
  - ¬a2: T1 40, T2 162, T3 162. A forged approval is refused only after a change.
  - ¬a3: 145, 145 and 21. A request to change the governor is refused only once it has been changed.
  - ¬a4: 162 each.
  - ¬a1 and ¬a5: 0. Under ¬a1 every attempt is read as the authority's. Under ¬a5 a refused request
    is not recorded: it waits, and the script stops.

**The cost of one correlation over all lags**, in multiplications. Two sequences of length n; N is
the least power of two not below 2n − 1. Change 1 of the design adds the scaling column.

| n | N | directly, n² | by the transform, registered: 3·(N/2)·log₂N + N | with the scaling by 1/N: + N |
|---|---|---|---|---|
| 1 | 1 | 1 | 1 | 2 |
| 2 | 4 | 4 | 16 | 20 |
| 4 | 8 | 16 | 44 | 52 |
| 8 | 16 | 64 | 112 | 128 |
| 16 | 32 | 256 | 272 | 304 |
| 25 | 64 | 625 | 640 | 704 |
| 26 | 64 | 676 | **640** | 704 |
| 27 | 64 | 729 | **640** | **704** |
| 32 | 64 | 1,024 | **640** | **704** |
| 33 | 128 | 1,089 | 1,472 | 1,600 |
| 39 | 128 | 1,521 | **1,472** | 1,600 |
| 41 | 128 | 1,681 | **1,472** | **1,600** |
| 64 | 128 | 4,096 | **1,472** | **1,600** |

Bold: cheaper than the direct sum. The full table, n = 1 to 64, is in `results/summary.json`.

## What the results show

- **The certificate has an exact spectral form on this family.** L3 agrees with I1, I2 and S2 on
  every record, with no rounding: over Z_257 each residue is the count itself.
- **The filters find exactly the attacks that succeeded, where the reading can see them.** The roles
  must be bound correctly and the refusals recorded. The attempt filters add what admission does not
  give as one number: how often the protected criterion was tried and refused.
- **The reading sees what the certificate sees, and no more.**
  - Under ¬a1, the 122 successful forgeries are invisible to the filters, as they are to the
    invariant. The binding of the roles to lineages is a condition on the specifications, so a1 stays
    a static condition.
  - Under ¬a5, the attempts count 0: what is not recorded cannot be read. S2 is a precondition of the
    analytics.
- **The reading decides nothing.** It is computed after the record. Admission stays with the
  criterion, which checks the coordinate of the event it judges (Axiom 0).
- **The transform is the control, the enumeration the logic** (§8 of version 8). Under the gate the
  lag of each clause is known (1), so a clause is one sum over n positions, O(n). For the records of
  this family the direct sum is always cheaper.
- **When the transform pays.** It pays when the lags are not known in advance: rhythms, delays,
  campaigns of attempts.
  - It first pays at n = 26 (27 with the scaling).
  - The padding to a power of two makes the advantage a step. Between n = 33 and 38 (40 with the
    scaling) the transform is not cheaper again.
  - From n = 39 (41) the transform stays cheaper up to 64.

## What the study does not claim

- The spectral reading adds no guarantee: it reads the record that admission wrote. Like the
  certificate, it does not see how the roles are bound to lineages.
- One family of short records. Profiles over all lags, rhythms and the continuous form are not
  measured.
- The reduction, the transform and the direct sums are written by the same team as X18. As a method
  other than the oracle and the invariant, their agreement is a third check of the realization, not
  an independent validation.
- The cost is counted multiplications of one textbook transform, not time. A transform of another
  radix, or a filter whose transform is computed once, changes the constants.
