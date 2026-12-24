# Order evidence for one admission: the outcome and the history it rests on (X4)

A verifier that holds the complete local streams of a record, but not their order, may know the
outcome of a judgment and the rule that made it, and still not know on which history it was made.
This study counts how many confirmations of order ("x before D" or "D before x", for one decision D)
such a verifier needs for two goals: **Q**, the activation in force and the outcome, and **B**, the
historical ground (the activation and the exact prefixes of the streams the contract names). It
repeats, on the unchanged examples `payment` and `passage/snapshot`, the measurements of Section 4.9
of a manuscript in preparation on minimal evidence of event order for machine-to-machine payments,
whose reported numbers are its registered predictions.

- [`DESIGN.md`](DESIGN.md): the definitions and the predictions, registered before the first run.
- [`run.py`](run.py): executes every order on a new record (a phase-3 step that invokes the
  abstractions in that order), verifies every record by R2, reads the intersection of each order
  from its record, and finds every cost by exhaustive search over sets of confirmations.

```bash
python experiments/order-evidence/run.py            # a few seconds; writes results/
python experiments/order-evidence/run.py --check    # computes everything again and compares
```

## The two systems

- **Part P, the second transfer** (`examples/payment`). Three requests R₁ < R₂ < R₃ of 50 from a to b,
  their checks F₁ < F₂ < F₃ (only the first passes), the first transfer T, the override O of the
  second request, and D, the judgment of the second transfer. The orders are the 168 linear
  extensions of these relations with Rᵢ < Fᵢ, F₁ < T < D, F₂ < O and F₂ < D. The contract for B names
  every stream that `transfer` reads.
- **Part S, a rule of the scheduler.** The verifier also knows that D is invoked between R₃ and F₃
  only after O. It holds in 136 of the 168 orders.
- **Part F, every subfamily.** All orders with the same intersection answer every confirmation alike,
  so the six intersections of Part P give 63 nonempty subfamilies and 192 pairs of a subfamily and
  its actual intersection.
- **Part N, the circle of the passage** (`examples/passage/snapshot`). Four members report and a
  merge records twelve rounds, in the order of the agenda; D, the one invocation of `passage`, is
  placed after each of the rounds M₃ … M₁₂, and, as a control, after each member report between M₃
  and M₁₂ (46 orders). The contract for B names the merge stream.

## Results

`results/summary.json`; one row per order in `results/payment.json`, `results/scheduling-rule.json`
and `results/snapshot.json`, one per pair in `results/subfamilies.json`. Every prediction holds.

| | Prediction | Result |
|---|---|---|
| P1 | 168 linear extensions, built stepwise and by filtering permutations | 168 both ways, the same |
| P2 | the surrounding events are admitted with the same payloads; R2 verifies every record; 18 events when D is admitted, 17 when refused | true in all 168 executions; the intersection read from each record equals that of its order |
| P3 | D is admitted exactly when O precedes it | 100 admitted, 68 refused |
| P4 | executions per intersection (D < R₃, R₃ < D < F₃, F₃ < D; O before / after D) | 7 / 15, 30 / 32, 63 / 21 |
| P5 | {O} is the only shortest proof of Q; the shortest proofs of B | a = 1; {O, R₃}, {O, R₃, F₃}, {O, F₃}: b = 2, 3, 2; d = r({O}) = b − 1, K = b |
| P6 | the size of the record revealed; also the number of events before D | a = 0 and b = 1, 2, 1; then b = 0 |
| S1 | the rule removes the 32 refused orders between R₃ and F₃ | 136 orders generated with the rule, the same as by filtering; 100 admitted, 36 refused; streams, candidates and outcomes as in Part P |
| S2 | the same 23 relations hold in all 168 and in all 136 orders | 23 and 23, the same; they have 168 linear extensions, so the 136 are not the extensions of any order |
| S3 | the 30 admitted orders between R₃ and F₃ | (a, b, d) = (1, 2, 2); Q needs {O}, B needs {R₃, F₃}; K_min = K_max = 3 = 2b − 1; the other 106 cost b |
| F1 | every first proof costs more than b only with all four outer intersections and the actual middle one | 2 of 192 pairs, each (a, b, d) = (1, 2, 2) and K = 3 |
| F2 | pairs by the number of intersections: no excess / excess by choice / excess always | 6/0/0, 30/0/0, 40/20/0, 40/20/0, 24/4/2, 6/0/0; K_max > b in 46 |
| F3 | restoring any one of the 32 excluded orders | b = 3 and K = 3 in all 32 |
| N1 | the same member streams, rounds, activation, candidate and positive outcome; R2 | true in all 46 executions |
| N2 | the first complete round | the third |
| N3 | the outcome needs no confirmation | a = 0 |
| N4 | ten distinct merge prefixes; b = d = r(∅) = K = 1 after M₃ or M₁₂, 2 after M₄ … M₁₁ | the same in the family of 10 and of 46 |

## What it shows

- **One outcome, ten histories.** The merge of the snapshot system makes the passage the same under
  every placement of D: the outcome needs no evidence of order. The history it rests on, the prefix
  of rounds the passage read, is different in each of the ten placements; one confirmation fixes it
  at the two ends and two in between.
- **The first proof matters.** A shortest proof of the outcome is not always part of a shortest
  proof of the ground. A rule of the scheduler that the verifier knows cheapens the direct proof of B
  from three confirmations to two, but a verifier that first receives the proof of Q still needs
  three in all (Part S); the classification of Part F shows that only two of the 192 subfamilies
  force this.
- **Complete streams are assumed.** Every surrounding event is present, as Lemma 8 of the base paper
  requires of a witness set. With the coordinates of every event (the skeleton) the order is known
  and no confirmation is needed; the study measures what a verifier needs when the contents travel
  without their positions.
