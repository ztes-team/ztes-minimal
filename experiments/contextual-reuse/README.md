# Contextual pruning and memoization in the OEE calculus

This self-contained supplement audits existing business examples. It adds no primitive to S1,
changes no admission rule and does not change the original systems. The companion
[formal note](formal.md) states the local preservation claim and its limits.

## Reproduce

From the repository root with Python 3.12 and the project dependencies installed, run

```sh
python experiments/contextual-reuse/paired_check.py --out observed.json
python experiments/contextual-reuse/local_equations.py --out graphs.json
python experiments/contextual-reuse/run.py --inspection --out report.json
python -m pytest -q tests/test_contextual_reuse.py
```

The tests compare each generated JSON value with its archived counterpart. Run
each driver as a separate process. Python 3.12 and the project dependencies are
sufficient. These checks accompany §5.4 of the base paper and are outside the registered series X1–X33.

## What the checks establish

* [paired_check.py](paired_check.py) produces [verification.json](verification.json).
  It enumerates 1,296 key and target pairs, including 462 with a unique table on
  attained keys. It compares the two tagged outcomes and Pending under each of
  four criteria on two contents. All 36 ordered comparisons satisfy the record
  criterion of Corollary 14. Ten have equal records with different full observations. In two,
  equal append bits conceal distinct records. These are comparisons at the
  admission interface, not competing outputs of a deterministic invocation.
* The same driver pairs two runs of [payment](../../examples/payment) after
  phases 1 and 2. Only the reference disables the filter index. Both use the
  sequence `TORFTORFTOTRFOTO` of transfer, override, requests and fraud_check
  calls (T, O, R, F respectively). All 16 status and payload pairs and all 16
  complete prefixes agree. Both 18-event records replay. Calls to the predicate
  `not x['passed']` fall from 11 to 3. The runtime string `Not Yet` on an attempt
  does not establish reachability in Definition 6. The two runs agree at each
  step, but across steps the same transfer of 50 is refused at 9 and admitted
  at 11 after authorization at 10. A shadow cache that repeats the first verdict
  by payload alone fails at steps 9 and 15. It never writes to the record.
* [local_equations.py](local_equations.py) produces [local_equations.json](local_equations.json).
  Compare A = a, B = g(A), Z = h(A,B) with B′ = b, A′ = k(B′), Z′ = m(A′).
  The first two ports are bits. The last reports Pending or a completion with
  content 0 or 1 (`Done` in the fixture). Test b = B, k(B) = A, m(A) = Z on the
  reference values. Of 648 × 72 pairs, all 3,888 locally certified pairs
  preserve all ports. Another 11,664 agree at the terminal port despite a
  failed equation. Each local equation has a witness where it alone fails
  and the terminal result changes. The enumeration illustrates the sufficient
  conditions of Proposition 21. Its proof is independent of these finite counts.
* [run.py](run.py) with `--inspection` reproduces [results.json](results.json).
  The inspection field includes a fixed-history key that fails after an update.
  Omitting the flag skips that field. The driver counts graph checks by profiling
  and restores the prior observer. The four-cell study varies policy and therefore
  compares projected business outcomes. Only the paired payment test above holds
  the full specification fixed across the filter comparison.

## A four-cell comparison

The supplied scaling and scaling-pruned systems settle the same eight claims, in pairs
S2/T2 through S5/T5. A control for each system sets all policy precedent lists to empty
in memory **before** registering the specifications. Every run is replayed under its
own recorded specifications. We compare the eight settlement payloads by case after
excluding origin and publication. The four execution histories can differ.

| Planner and availability of precedents | Tested orders | Ontology checks | Criterion checks | Total checks |
|---|---:|---:|---:|---:|
| Original, hidden | 816 | 816 | 824 | 1640 |
| Pruned, hidden | 68 | 68 | 76 | 144 |
| Original, visible as declared | 408 | 412 | 416 | 828 |
| Pruned, visible as declared | 34 | 38 | 42 | 80 |

A test is identified by the claim and ordered payment tiers. A check is a call to
`proof_error` in a fresh evaluation of the plan ontology or criterion at the recorded
prefix of an admitted plan. Each of these eight plans is re-evaluated once on each side.
The metric excludes other invocations, execution of the driver, publication, indexing,
final settlement and full replay.

The driver compares the sets of actually tested orders. The two omissions overlap in
374 orders. The remaining 34 orders are exactly the intersection of the two individual
retained sets. Each of the 748 omissions under pruning alone has a retained strict prefix
refused for priority, and its full reference outcome also reports priority. A short
payment can be completed with another tier and is not such a certificate. The set
intersection is an observed equality for this fixture. No independence axiom is used.

## Negative controls

* The filter sees equal payloads at two positions, revisits shorter prefixes and reads a
  changing limit. It preserves multiplicity and handles the external limit separately.
* The two disputes have distinct addressed diagnoses with equal reduced signatures.
  A visible plan can propose the same settlement content in two contexts while one policy
  excludes payment. Each run verifies its own record.
* In regions, a publication outside D's declared view cannot be cited.
  In governed, X owes 110 against a bound of 100 under the earlier rule. A mandate
  changes the rule. The actual settlement draws 60, 40 and 10. On the later inputs the
  earlier criterion refuses that content. This last check is a counterfactual evaluation.
* Under the new rule, F revalidates the graph and G cites publication 4. Citing
  publication 1 directly fails. The experiment also checks a wrong bound and authority.
* With `--inspection`, 69 report words under three policies give 207 first
  attempts. The program compares the profiles and tests the old shortest messages
  offline by evaluating all partial signs on the 16 cuts. This is separate from the
  actual release invocation.

## Existing code used

- [Filter semantics](../../ztes/model/epistemic.py)
- [Supply disputes](../../examples/computability/structural-memoization/experiment.py)
- [Payment rules and plan checking](../../examples/computability/structural-memoization/thread/governed/lib.py)
- [Existing thread tests](../../tests/test_structural_memoization_thread.py)

In version 8 of the base paper see Axiom 0 and S1, Definitions 6 and 10–12b, Propositions 14 and 21 and Corollary 14.
The study is a supplementary comparison. It does not claim a new benchmark identifier.
