# Inheritance across a new beginning: what a successor must keep (X1)

A successor may keep only part of a record: a pruned or archived record, a snapshot, or a record
moved to another substrate. This study asks which part it must keep so that an admission t, and
every admission its grounds depend on, still replays (R2), and whether the successor can tell from
what it keeps that the part is enough. It executes Lemma 8, Counterexample 6 and Corollary 11 of
§6.9 of the base paper, *A Calculus of Execution for Interacting Binary Relations*, version 8
(all versions: https://doi.org/10.5281/zenodo.20474341).

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run, with its one change
  (a sample of 30 deletions per target), also made before the first run.
- [`inherit.py`](inherit.py): read sets, witness sets, gapped replay, and the two verifiers.
- [`corpus.py`](corpus.py), [`run.py`](run.py): the records and the driver.
- [`../../examples/inheritance/witness`](../../examples/inheritance/witness/DESIGN.md): the
  counterexample as a system.

```bash
python experiments/inheritance/run.py            # a few minutes; writes results/
python experiments/inheritance/run.py --check    # computes everything again and compares
python experiments/inheritance/acceptances.py     # what the naive verifier accepted, and why
```

## Terms

- **Read set** of an event: what its checks read. For a specification event, every earlier version
  of its lineage and, for an ontology, the active criterion it is bound to. For an execution event,
  the events that admitted its ontology and criterion and, for each binding, `last` and `first` one
  event, `exists` one candidate, and every other select all events of its lineages before it
  (conservative for counts, filters and windows).
- **Witness set** W(t): the least closure of {t} under read sets.
- **Gapped replay**: every check of `ztes/substrate/replay.py` except the position and the hash link.
- **Skeleton**: the coordinates of every event. In ZTES Minimal each coordinate carries the address of
  the event before it, so the coordinates commit to every payload.
- **Skeleton verifier**: holds the skeleton and the payloads of an inheritance S, and refuses when a
  read it sees in the coordinates is missing from S. **Naive verifier**: holds the events of S only.

## Records and targets

47 records: 26 systems of `examples/` executed under the agenda and 21 archived records of
`examples/computability`. 114 targets: 67 governing events (a specification version after the
first, or an event that carries specifications) and 47 results (the last execution event before
the KPI profile).

## Results

Every hypothesis holds as registered (`results/summary.json`).

| | Hypothesis | Result |
|---|---|---|
| H0 | every record passes full replay and gapped replay of the whole record | 47 of 47 |
| H1 | from S = W(t), both verifiers accept t (Lemma 8) | 114 of 114 |
| H2 | the skeleton and the specification and boundary payloads of W(t) suffice; every other payload recomputed equals the recorded one (Corollary 11) | 114 of 114 |
| H3 | single deletions from W(t): the skeleton verifier refuses all; the naive verifier accepts some (exploratory) | 1,612 deletions: the skeleton verifier refuses all; the naive verifier accepts 5, in `payment` (2), `thread/governed`, `archive/.../cold` and `archive/.../parity` |
| H4 | the counterexample: the inherited records agree except the hash link of `target`; the naive verifier accepts both; the skeleton verifier accepts C′ and refuses C; `target` tested the reading 3 in C and 1 in C′ | holds |
| H5 | size and composition of W(t) (descriptive) | below |

**What a successor must keep.**

- A governing event needs little: a median of 4 events (2 to 88), 2.8% of its record at the median.
  A new specification version reads the earlier versions of its lineage and the criterion it is
  bound to.
- A result usually needs most of its record: a median share of 97% (32% to 99.9%). The examples
  accumulate: most of their bindings read `all` or `count` of a lineage.
- With the skeleton, only the evidence must be inherited as payloads: specification and boundary
  events, 19% of the events of the result witness sets and 45% of their payload bytes. Everything
  else is computed again and authenticated by the hash links.

**Why the skeleton is needed.** The naive verifier accepted 5 of the 1,612 incomplete inheritances.
In each of them an event of the witness set reads, on the inherited record, inputs other than those
it read at admission, and its verdict is still true ([`acceptances.py`](acceptances.py),
`results/acceptances.json`; this look was not registered). In `payment`, the last transfer is
accepted from an inheritance without the first transfer: its own count is one lower, so it reads
request 1 instead of request 2, and the two requests have equal payloads. It is also accepted
without the fraud check of request 3, which its criterion reads among all checks. The skeleton
verifier refused all 1,612, because the coordinates show every event that a read selects.

## Files

`results/records.json` (one row per record), `results/targets.json` (one row per target, with the
deletions the naive verifier accepted), `results/h4.json`, `results/summary.json`,
`results/SHA256SUMS.txt` (for these four), and `results/acceptances.json` from `acceptances.py`.
