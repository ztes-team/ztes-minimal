# inheritance-witness: an omitted reading looks like one that never existed

The executed form of Counterexample 6 of §6.9 of version 8 of the base paper (inheritance without
the skeleton),
used by `experiments/inheritance` (H4).

- `beta` records the readings of `V = [1, 3]`, one at a time; its criterion admits only odd readings.
- `gamma` records one event of another lineage.
- `target` reads the **latest** reading of `beta` and admits `{"ok": true}` when it is odd. Its
  candidate does not depend on the value, and every reading of `V` is odd, so the verdict alone does
  not say which reading was tested.

Under the agenda the order is `beta`, `gamma`, `target`, `beta`: `target` reads the reading 1.

The study builds two other valid records of the same specifications by invoking the abstractions in a
chosen order (both orders are allowed schedules):

| Record | Phase 3 | `target` tested |
|---|---|---|
| C | `beta` (1), `beta` (3), `target` | the reading 3, at position 8 |
| C′ | `beta` (1), `gamma`, `target` | the reading 1, at position 7 |

Omit position 8 from both. The inherited records have the same events at the same positions, except
for the hash link of `target`, which commits to the omitted event without revealing it. Gapped replay
of `target` passes on both. A verifier with the coordinates of every event (the skeleton) sees that
position 8 of C is a reading of `beta`, so the witness set of `target` contains it and the inheritance
is refused; for C′ position 8 belongs to `gamma` and the inheritance suffices.

## Supplementary example

[What does a projection preserve?](PROJECTION.md) compares two schedules with equal readings.
It runs separately from X1 and X33 and leaves the registered inputs and results unchanged.
