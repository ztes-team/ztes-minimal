# Replay from separate logs (X33)

Given separate ordered logs, which comparisons suffice to check the recorded content of an
admission? Corollary 12 (§6.9) of *A Calculus of Execution for Interacting Binary Relations*,
version 8 (all versions: https://doi.org/10.5281/zenodo.20474341), gives a sufficient condition.
Assume a valid history, complete authentic logs within the declared scope, known bindings,
streamwise selectors and any required merge evidence. The latest applicable declaration in
each binding log governs. At most two reliable comparisons with the admission certify a
proposed boundary per stream. X33 tests the criterion on recorded content. It does not
rerun the ontology or reconstruct the full order.

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run.
- [`run.py`](run.py): the driver. `systems/`: three small systems, written by `systems/generate.py`.

```bash
python experiments/separate-logs/run.py            # half a minute; writes results/
python experiments/separate-logs/run.py --check    # computes everything again and compares
```

## Every admission of the corpus

The [X1 corpus](../inheritance/README.md) contains 47 records with 5,061 entries, comprising 47 genesis entries, 735 separate registrations and 4,279 execution events. For each
event, the driver recovers the last criterion declaration strictly before the target in the
version log. It uses that specification to select the inputs and judge the recorded content.
It separately checks the recovered address against the recorded reference. A missing prior
declaration stops evaluation. Declarations carried by the target itself apply only later.
The driver derives the cuts from the original positions and tests three joins. Two concatenate
the streams in declaration order and reverse declaration order. The third uses a seeded random
interleaving. Each preserves the order within every stream.

| Part A | Events | Log occurrences | Comparisons |
|---|---:|---:|---:|
| In scope | 4,099 | 5,441 | 6,652 |
| Outside scope | 180 | 1,019 | 1,394 |
| All records | 4,279 | 6,460 | 8,046 |

The syntactic filter excludes 38 of 339 record–abstraction–version combinations. It flags
multi-stream uses of `last`, `first`, `all` and `map`. It cannot establish all the hypotheses
of Principle R or Lemma 6. All 38 excluded combinations belong to `structural-memoization`
and use a binding sensitive to order across streams. In both groups the
version matches and the verdict is true on all three tested joins. This observation does not
extend the corollary to arbitrary joins of the excluded streams.

Each occurrence counts the criterion version log or one declared stream other than the event's
own, once per admission. The event's position in its own stream is given. Comparisons certify
a cut by testing the existing neighbours on either side, excluding the target itself. The
table sums these certificate sizes. It counts neither calls to binary search nor the cost
of establishing a trusted order. A named read may end before this cut and then requires
separate evidence of its bound length.

### Part B. Moving one cut

For the in-scope events the driver moves one other stream's cut one step in either feasible
direction, holding the criterion, content and other cuts fixed. A shifted input need not arise
on a valid execution prefix. Of **1,914 shifts**, **1,090** yield false, **810** yield true and
**14** yield no verdict. At least one shift changes the Boolean verdict for 636 distinct events.
The eight events with a failed evaluation also have a different shift yielding false.

All 14 failures occur in four archived `goldbach-governed-convolution` records. Shortening `left`
or `right` by one entry makes `answer/criterion.v1` index beyond the available list. ZTES reports
`SpecError` with `IndexError`. A failed evaluation supplies neither a Boolean verdict nor evidence
of an ordinary wait. The old count of 1,104 combined these failures with false verdicts. The
[dated correction](DESIGN.md#changes) leaves P3 supported by the 1,090 Boolean changes alone.

For instance, at position 24 in `unchanged`, the shifted left cut is zero.
The original prefix passes. Reachability of the altered input is a separate question.
S1.2 requires a total criterion over its declared product. A totality flag and
selector defaults cannot establish that property for arbitrary bodies. The
archived specification remains available unchanged for this diagnostic.

For a small example of how a projection retains the inputs needed by a particular judgment, see
[Projection in the witness system](../../examples/inheritance/witness/PROJECTION.md).

## How few comparisons

Part C enumerates every order of the inputs of three small systems. For each admitted
payment the certificate search ranges over **all** combinations of other stream prefix
lengths, including those at which the payment would fail. The registered `a` (written
`a_F` here) is the least number of comparisons fixing the verdict. The registered `b` fixes the
active version and all declared input cuts in these systems. The following distinction concerns
the interpretation of the results and adds no prediction to the registered study.

* **Renewal.** In [`consent`](systems/consent/DESIGN.md), a payment follows a grant and a renewal.
  Either event preceding the payment certifies the verdict by one comparison. Only the renewal
  also fixes the cut by itself. Starting from the grant requires one further comparison.
* **Change of terms.** In [`terms-governed`](systems/terms-governed/DESIGN.md), a governing event G
  activates a second criterion version. In [`terms-data`](systems/terms-data/DESIGN.md), one
  fixed version reads the change as data. Before the change, `b` is two in the governed system
  and three or four in the fixed system. The additional cost fixes the second party's cut.
  After the change, `b` is four in both systems.

For an admitted payment after G, both consents precede payment and the second party's objection
follows it. These three comparisons force a positive verdict under either version. With G before
payment, dropping any one of the three permits a negative verdict. Thus `a_F = 3`. The comparisons
leave G's position open. To fix the active criterion **and** the verdict (`a_Q`) requires the
fourth comparison, so `a_Q = 4` in `terms-governed`. In `terms-data`, activation is fixed from
the outset and `a_Q = 3`. Identifying the applicable terms as well as the verdict costs four
in either design. The `a` field in `least.json` always measures the verdict alone.

The full theory of this evidence, for payments on a blockchain, is in OEE Blockchain
([map](../../docs/map.md#repositories)).

## Files

`results/corpus.json` (per record and criterion), `results/least.json` (per place of the payment),
`results/summary.json` (the predictions), `results/SHA256SUMS.txt`.

In `corpus.json` each failed evaluation records the zero-based position in the original record,
the stream, signed shift and diagnostic. Rows without failures omit these fields. The driver
writes UTF-8 with LF line endings. `--check` verifies the regenerated files and the checksum
manifest after normalizing checkout line endings to LF.
