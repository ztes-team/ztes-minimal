# Delay and replay on copies (X32)

Study X32 examines §5.7 of [*A Calculus of Execution for Interacting Binary Relations*, version 8](https://doi.org/10.5281/zenodo.20474341).
Each worker runs the same Z₀ on a separate store. The study asks which observations agree across
copies, which judgments can be verified again and which resource policies a system must supply.

- [Registered design](DESIGN.md) and [interpretation of the results](DESIGN.md#changes).
- [Copies and schedules](copies.py), [judgments and order search](order.py), [driver](run.py).
- [Generator](systems/generate.py) for the twelve small systems.

```bash
python experiments/delay/run.py            # recompute and write results/
python experiments/delay/run.py --check    # recompute and compare with the archive
python experiments/delay/run.py --fast     # reduced sample, all predictions, no file writes
```

## The calculus on copies

Axiom 0 applies to a worker's ordered local prefix. A message carries a stream address,
payload, version references, any carried specifications and the read lengths. Each receiving
copy appends at its own next free position after the required inputs arrive. The workers
share no store. The local append rule still applies in each copy.

At a fixed stream position, Corollary 15(i) concerns equality of the distributed value under
the hypotheses of [the distribution guide](../../docs/distribution.md#local-tests-and-retained-writes).
Distinct local sequences may yield different predecessor links and local positions. The read
lengths accompany the value as evidence. A duplicate message adds no second event to the
distributed stream.

**Three comparisons.** In the 323 runs of nine determinate systems, all final copies agreed
with the reference execution on the payload streams compared by `streams` (excluding `profile`).
In 239 runs, two copies differed in the order of events. The separate conflict check
`content` compared local writes at each address on payload, both version references and
carried specifications. It found no discrepancy in these 323 runs, 160 of them with two workers for each determinate lineage. Read lengths can differ.
The third check took one representative per address from the first final copy of each run.
Across all 483 runs, all 41,934 representatives passed the version and criterion checks on the
recorded reads.

**Replay on receiving prefixes.** Each failure column counts runs with at least one failing
copy. Judgment replay checks the recorded content. Full replay additionally recomputes
internal content by applying the ontology to the receiving prefix.

| Systems | Runs | Judgment replay failures | Full replay failures |
|---|---:|---:|---:|
| Nine determinate systems | 323 | 0 | 0 |
| `direct` | 40 | 29 | 29 |
| `snapshot` | 40 | 40 | 40 |
| [`snapshot-named`](systems/snapshot-named/DESIGN.md) | 40 | 0 | 40 |
| `prime-witnesses` | 40 | 0 | 32 |

The criterion of `snapshot-named` reads lengths from the recorded content. Its ontology
computes the lengths present on the receiving copy. The judgment survives changes to those
lengths even when the original realization cannot be reproduced. Proposition 20 requires
the realization of the bound invocation to be preserved too, together with all the inputs
needed to construct the logical event.

**Orders of a fixed set (Lemma 12).** A final state with conflicting contents is counted
separately. Where equal contents have several read histories, the search takes one
representative per address. For each of the 75 resulting final sets in the small systems,
[order.py](order.py) compared the graph with all read-respecting orders.
The archived `valid` count records those passing the local index, version and criterion
checks. A judgment is evaluated on the stream prefixes in canonical stream order. This
search does not independently reconstruct the constructor output or rerun the ontology.
The graph and the search agreed in these sets and in 46,656 abstract four-event instances
with individual objections specified in advance. In the 2,000 controls with joint failures,
the last event always had both members of its forbidden pair before it. No order passed,
although there was no individual objection. This illustrates the joint hypothesis of Lemma 12(ii).

**Version changes.** In [`change-foreign`](systems/change-foreign/DESIGN.md) a different
stream changes the criterion. In 68 of 304 schedules no read-respecting order of the final
set passed the checks (Counterexample 7). In [`change-own`](systems/change-own/DESIGN.md)
the governed lineage carries its own change. All read-respecting orders passed in all
1,782 schedules.

## The rule of a system: one account, three specifications

The account holds one unit and each of `p` and `q` requests one unit. Both withdrawals occur
in four of six schedules of [`withdrawal-open`](systems/withdrawal-open/DESIGN.md).
Each criterion accepts its recorded read count. In [`withdrawal-latest`](systems/withdrawal-latest/DESIGN.md)
each criterion tests the current count. If both withdrawals occur, neither order passes
both judgments. Axiom 0 supplies the admission rule. The example supplies the account policy.

| Specification | System | Sequences | Outcome | Price |
|---|---|---|---|---|
| (1) the account is an abstraction whose stream orders the requests | [`withdrawal-account`](systems/withdrawal-account/DESIGN.md) | 3,866,440 | one withdrawal, the first in the stream of `account` | the claims pass through one stream, named by its one writer |
| (2) both contenders record a claim or a pass; one rule over both entries | [`withdrawal-agreement`](systems/withdrawal-agreement/DESIGN.md) | 132 | always the same withdrawal, also with two workers for every lineage | the wait for the slower entry; if it never comes, nothing is admitted ([`silent`](systems/withdrawal-agreement-silent/DESIGN.md)); a [pass](systems/withdrawal-agreement-pass/DESIGN.md) lets the other through |
| (3) both are admitted and one is compensated | [`withdrawal-compensation`](systems/withdrawal-compensation/DESIGN.md) | 108 | a compensation in exactly the 104 sequences that admit both, always the same one | the rule is broken until the compensation |

**Replacing a worker needs no agreement (Corollary 13).** [`withdrawal-successor`](systems/withdrawal-successor/DESIGN.md)
gives `account_2` a separate lineage while `account_1` may still write. No address received two
contents in the search over 93,158 states, and nobody established whether `account_1` had stopped. Every read-respecting order of each final set passed
the local index, version and criterion checks. Of the **34 distinct final sets**, both accounts
selected the same request in 15, different requests in 16, and only `account_1` selected a request
in three. A compensation occurred exactly when both distinct withdrawals `p` and `q` were
admitted. It reversed the withdrawal that `account_1` did not select. The choice depends on
the recorded inputs, which may themselves vary across schedules.

In the [stopped control](systems/withdrawal-successor-stopped/DESIGN.md) only `account_2`
authorized a withdrawal. No compensation occurred. Two workers writing to one lineage outside
the determinate class can put conflicting contents at one address, motivating (W2).

## Files

`results/lemma12.json` covers the abstract instances and controls. `results/copies.json`
contains one row per sampled run. `results/small.json` reports conflict-free final sets
and counts schedules with conflicting contents separately. `results/summary.json` reports
the predictions. `results/SHA256SUMS.txt` lists checksums for the four files.
