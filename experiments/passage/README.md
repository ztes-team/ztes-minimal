# Synchronized passage: where the nondeterminism of a common decision lies (X2)

n members each report presence on their own lineage. A passage is admitted once, when all of them
are present together. Coincidence of n streams is an observation across streams, so under
Principle R it must first be recorded by a merge abstraction, and the passage reads the merge. This
study executes Corollary 10 of §6.9 of the base paper, *A Calculus of Execution for Interacting
Binary Relations*, version 8 (all versions: https://doi.org/10.5281/zenodo.20474341), and measures
how long a passage waits.

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run.
- [`../../examples/passage`](../../examples/passage/README.md): the three systems.
- [`run.py`](run.py): the driver.

```bash
python experiments/passage/run.py                     # about two minutes; writes results/
python experiments/passage/run.py --check             # the oracle and the agenda runs again, compared
python experiments/passage/run.py --check --workers   # also the 90 runs by workers
```

## Part A: three regulators on ZTES Minimal

Four members, each with its own random source, at most 12 reports, a report present with
probability 0.7. Each system runs once under the agenda and 30 times by workers, one Z₀ per
abstraction, each pausing at random before every invocation: 31 schedules.

| System | The passage reads | Member streams | Merge streams | Passage outcomes | |
|---|---|---|---|---|---|
| `rhythm` | a merge whose round r pairs the r-th report of every member | 1 | 1 | 1 (round 3) | the same passage under every schedule: Theorem K with no merge input |
| `snapshot` | a merge that records the latest reports whenever a report arrives | 1 | 31 | 9 (no passage among them) | each passage determined by its merge stream: Corollary 10(a) |
| `direct` | the latest report of every member, without a merge | 1 | — | 16 | the passage depends on the serialization while every stream it reads is the same: outside Principle R |

Every record replays (R2). In every run of `rhythm` and `snapshot` whose merge stream contains a
complete round (31 and 23 runs), the passage is admitted: Corollary 10(b).

## Part B: the waiting time

Corollary 10(c) says that executions which never pass are meager when the passage stays reachable;
it says nothing about when. The rhythm merge in plain Python, 2,000 runs per cell, first complete
round:

- **memoryless** members, each report present with probability p: the mean is p⁻ⁿ, as predicted;
  for p = 0.7, 4.4 rounds for n = 4, 16.7 for n = 8 and 293 for n = 16 (p⁻ⁿ: 4.2, 17.3, 301);
- **holding** members, which stay present once present: the mean is the expected maximum of n
  geometric waits, which grows as log n; for p = 0.7, 2.2, 2.8 and 3.3 rounds.

Every cell agrees with its prediction within four standard errors, and every run passes within the
horizon of 2²⁰ rounds (`results/summary.json`: B1–B3).

## Files

`results/ztes.json` (per system: streams, passages, checks), `results/oracle.json` (per cell),
`results/summary.json`, `results/SHA256SUMS.txt`.
