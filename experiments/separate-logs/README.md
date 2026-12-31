# Replay from separate logs (X33)

A verifier receives the complete log of every lineage, but not how the logs interleave. Which facts of order
does it need to judge one admission again? Corollary 12 (§6.9) of the base paper, *A Calculus of Execution for
Interacting Binary Relations*, version 8 (all versions: https://doi.org/10.5281/zenodo.20474341), answers: the
place of the admission in each log its criterion declares, at most two comparisons per log.

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run.
- [`run.py`](run.py): the driver. `systems/`: three small systems, written by `systems/generate.py`.

```bash
python experiments/separate-logs/run.py            # half a minute; writes results/
python experiments/separate-logs/run.py --check    # computes everything again and compares
```

## Every admission of the corpus

The corpus is that of study [X1](../inheritance/README.md): 47 records with 4,279 execution events. Each event is
judged again on a record joined from its declared logs, cut at the event, in three orders that ignore the original
one.

| | |
|---|---|
| events whose criterion reads no order between logs | 4,099 of 4,279: the version in force is recovered and the criterion is true in all three orders |
| criteria outside the condition of the corollary | 38 of 339, all in the family of `structural-memoization`: they read several lineages through one binding. Their 180 verdicts do not change in the three orders either |
| comparisons used | 8,046 over 6,460 logs, never more than two for one log |
| a cut moved by one event | 1,914 moves, 1,104 of which change the verdict (636 events): the place in the logs is needed |

## How few comparisons

Executed in every order of the inputs, with the least numbers found by exhaustive search.

* **Equality in the reduct (§4.3.4), [`consent`](systems/consent/DESIGN.md).** A payment follows a grant of consent and its renewal.
  The place of either event certifies the verdict by one comparison. The certificate with the renewal also shows
  which consent was in force; the one with the grant needs one comparison more.
* **A rule as governance or as data (§4.2.7), [`terms-governed`](systems/terms-governed/DESIGN.md) and [`terms-data`](systems/terms-data/DESIGN.md).** The terms of a
  payment change once, by a new version of the criterion or as a datum that one fixed criterion reads. After the
  change the evidence for the terms and all inputs costs the same, four comparisons. Before it the governed
  design needs two and the fixed criterion three or four, because it declares a stream that only the later
  terms read.

The full theory of this evidence, for payments on a blockchain, is in OEE Blockchain
([map](../../docs/map.md#repositories)).

## Files

`results/corpus.json` (per record and criterion), `results/least.json` (per place of the payment),
`results/summary.json` (the predictions), `results/SHA256SUMS.txt`.
