# How much of an inspection history survives a change of rule?

The [inspection example](../../examples/inspection/DESIGN.md) uses both
clearances. Here the authority successively requires both clearances (v1),
the left clearance (v2), and the right clearance (v3). Every version still
requires **both reports** and proposes their lower grade. The question is
which information lets a reader answer **any** of these queries on the
same report history, with the requested rule supplied separately.

From the repository root, run

```sh
python experiments/inspection-evolution/run.py --check
```

Without `--check` the driver regenerates [results.json](results.json). It
loads the original system, adds two criterion specifications in memory,
and creates a fresh record for each report word and rule. After the reports,
Z₀ registers zero, one or two successive revisions under the root criterion.
The original realization stays active. Only then does the first release
attempt take place. Each of the 207 records undergoes full replay. Rejections
and pending attempts leave no execution entry.

## The coarsest sufficient partition

Fix the report streams, the item and zero prior admissions of `release`.
For each of the 69 interleavings of report prefixes, the task is to recover
both the partial realization and the Boolean judgment for every integer
grade supplied. The code probes −1, 0, 1, 2 and 3. The proof for all integers
uses the equality test in each criterion.

Write m for the lower grade and L, R for the latest clearance bits. When
either report is absent, the realization is undefined and every supplied
grade fails. Otherwise the realization gives m. A grade w passes exactly
when w = m and the relevant bit Q is true. Thus the missing symbol or (m, Q)
suffices. Conversely, definedness identifies the missing case, the output
gives m, and the judgment at m recovers Q. This proves minimality for each
version separately. Each of the five values occurs.

For several rules a sufficient view must determine every component answer.
Their tuple in turn answers each query. Its fibers therefore give the
coarsest common refinement. The table counts these fibers in the actual
family. The last three columns count individual first attempts per rule.

| Rule added | Q | Sufficient data for all rules so far, when complete | Alone | Together | Pending | Rejected | Admitted |
|---|---|---|---:|---:|---:|---:|---:|
| v1 | L ∧ R | (m, L ∧ R) | 5 | 5 | 7 | 32 | 30 |
| v2 | L | (m, L ∧ R, L) | 5 | 7 | 7 | 19 | 43 |
| v3 | R | (m, L, R) | 5 | 8 | 7 | 19 | 43 |

At m = 1 the pairs LR are FT, TF and TT. At m = 2 all four pairs occur.
With v1 and v2, FT and FF coalesce at m = 2. The common counts are
1 + 2 + 2, 1 + 3 + 3 and 1 + 3 + 4, including the missing case. These are
counts of distinguishable answers. They do not measure the cost of obtaining
reports or preserving addresses and authority.

* Cuts (1, 2) and (2, 3) both give (2, F) under v1. Only the former passes v2.
  Conversely (1, 1) and (3, 2) coincide under v2 and differ under v1.
* Cuts (2, 3) and (2, 2) agree on both previous queries. Only the former
  passes v3. Even identical outcome totals for v2 and v3 conceal this change.

The decoder knows the requested version. The summary of the report word is
fixed before that choice. Rules 2 and 3 together already require eight classes
because their answers recover both bits on a complete pair. The summary
need not support its own update. LR and LLLR agree under all three rules.
Append R to each report word before attempting release. The two proposals
are now 2 and 1. The [contextual reuse checks](../contextual-reuse/README.md)
verify both statements from the actual profiles.

## Scope of the reusable evidence

**Positive pattern (§5.4).** The study fixes the item, the channel specifications
and the release realization. On these first-attempt prefixes, `match` checks
the requested criterion, excludes earlier releases and binds the latest
reports. A complete pair supplies the minimum. The driver also checks the
realization version and compares the prediction with the attempted release.
For other governed histories, revalidate every binding on which the plan relies.

**Certified anti-pattern.** For a complete pair, a withheld clearance
required by the active version certifies failure for every supplied grade
at this cut. Its false conjunct is independent of w. For example, at
(1, 2) the right withholding blocks v1. Changing the version to v2 or
extending the reports to (1, 3) under v1 invalidates this exclusion.
The test covers no future continuation. The study uses predefined schemas
and makes no claim of learning, publication or pruning.

**Execution analogy (Definition 12).** For comparison, embed scheduled
proposals in contexts (source, local count k, supplied Report). All three
comparison realizations return the supplied report. Each channel requires
its own tag, k < 3 and the scheduled report at k, with k starting at zero.
The lower-ranked B accepts either tag and any report with grade 1 or 2 and
a Boolean clearance. The successful domains of the channel tests lie
strictly inside B's domain. At k = 0 the left channel rejects (1, T) and
the right rejects (2, T), both accepted by B. These are checks in the
embedded comparison domain. The running channels generate their scheduled
reports internally.

B declares the two content reductions to return the pair (grade, clearance),
forgetting the tag and position. Its comparison is equality. In the record
for LRRR the first left and third right entries occupy positions 7 and 10.
Both reduce to (2, T). They retain distinct addresses. This comparison
creates no B-event and confers no right to substitute one source for the
other. The two v2 judgments at (1, 2) and (2, 3) show why the side matters.

**Historical control.** In an additional record, v2 admits grade 2 at
(1, 2) before v3 is registered. Full replay and judgment-only replay
recover v2. A separate offline check applies v3 to the original inputs
with zero earlier releases and returns false. This isolates the effect
of the rule from the one-release limit. Retaining a richer view for
future questions leaves the recorded judgment in force.
