# What does a projection preserve?

Run [the example](projection.py) from the repository root with the usual ZTES environment.

```bash
python examples/inheritance/witness/projection.py
```

This supplementary example is independent of the registered studies [X1](../../../experiments/inheritance/README.md)
and [X33](../../../experiments/separate-logs/README.md). It uses the witness specifications in a
temporary directory with two equal readings, `V = [7, 7]`. The original `V = [1, 3]`, the criterion
of `target` and the substrate remain unchanged.

## Two histories

Each row describes the prefix just before `target`. Both complete records pass replay.
Addresses count execution events within a lineage from one. Record positions start at zero.

| Phase 3 schedule | Latest reading | Judgment | Count before target | Source address | Record position of source |
|---|---|---|---:|---|---:|
| `beta gamma target beta` | `{"v": 7}` | true | 1 | `(beta, 1)` | 7 |
| `beta beta target gamma` | `{"v": 7}` | true | 2 | `(beta, 2)` | 8 |

The criterion sees `done = 0` and the proposed content `{"ok": true}` in each history.
Under these fixed conditions it checks whether the latest reading is odd. The two readings
agree in content. They occupy distinct addresses. Equality of content gives no identity
of occurrences across histories.

## Two questions

On a family of histories a goal `g` factors through a projection `p` exactly when
`p(x) = p(y)` implies `g(x) = g(y)` for every pair in that family. The program checks all
pairs of the two histories above.

* **Was the content admitted?** The judgment factors through `last` on this family.
* **Which reading was tested?** Its address does not factor through `last`. It does factor
  through `(last, count)`. The example evaluates `count` separately for the observer.
  The criterion of `target` still reads only `latest` and `done`.

For one complete, unfiltered, nonempty stream `beta`, a prefix containing exactly `n` readings
ends its portion of that stream at `(beta, n)`. Thus the stream name and count alone suffice
for the address in this setting. To identify the corresponding event in a particular record,
the verifier also needs an authenticated mapping from stream addresses to that record.
Here the complete replayed record supplies the mapping for the check. The pair of observed
values cannot authenticate the mapping or establish completeness.

In the first schedule the second reading occurs *after* the target. Counting the final stream
would give two in both histories. This is why the count must refer to the target's cut,
the order information studied in X33. The example makes no claim of minimality or of
sufficiency for filtered or merged streams.
