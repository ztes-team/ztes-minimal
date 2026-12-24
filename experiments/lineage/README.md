# A lineage of successors: how long the grounds of an inherited rule stay verifiable (X3)

Section 6.9 of the base paper, *A Calculus of Execution for Interacting Binary Relations*, version 8
(all versions: https://doi.org/10.5281/zenodo.20474341), states what one successor must keep to verify the
grounds of an admission: a witness set (Lemma 8) and, with the skeleton, only the payloads of its
specification and boundary events (Corollary 11). Its open problem "Successive inheritance" (§10.3)
asks what happens across many successors. This study executes that question: a lineage of ten
holders passes a record on, and every transfer loses each payload copy independently with
probability λ.

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run, with its changes.
- [`run.py`](run.py): the oracle (numpy, on positions) and the ZTES sample, with the verifiers of
  [`../inheritance/inherit.py`](../inheritance/inherit.py).
- [`exact.py`](exact.py): exact binomial tails for the checks of one target (not registered).
- [`../../examples/lineage/chain`](../../examples/lineage/chain/DESIGN.md): ten generations, each
  with an observation, a result under the rule in force, an anticipation, and a governing event
  that carries the next rule.

```bash
python experiments/lineage/run.py            # about two minutes; writes results/
python experiments/lineage/run.py --check    # computes everything again and compares
python experiments/lineage/exact.py          # exact tails for the checks that fail
```

## The model

- **Policies.** What a holder does before it passes the record on:
  - **P0, copy:** passes on what it holds; the naive verifier.
  - **P1, skeleton:** keeps the coordinates of every event; the skeleton verifier; repairs nothing.
  - **P2, recomputation:** as P1, and recomputes every missing internal payload whose reads it holds
    (Corollary 11). Only the evidence (specification, boundary and genesis payloads) can then be lost
    for good.
  - **P3_r, recording again:** as P2, and keeps r copies of every evidence payload of the witness
    sets of the record's targets, restored from any surviving copy; the skeleton authenticates each
    copy.
- **Part A:** the 47 records and 114 targets of the inheritance study (67 governing events, 47
  results), each held whole by the first holder.
- **Part B:** the chain of ten generations. Holder h adds the segment of generation h, complete;
  the targets at holder g are the oldest governing event and the newest one.
- **Predictions:** (1 − λ)^{a(W)} under P0 and P1, (1 − λ)^{a(W_E)} under P2, and
  (1 − λ^r)^{a(W_E)} under P3_r, where a(X) sums the transfers that the events of X have passed.

## Results

`results/summary.json`; one row per cell and holder in `results/oracle.json`, one per verified case
in `results/ztes.json`.

| | Hypothesis | Result |
|---|---|---|
| L0 | the oracle and ZTES give the same verdicts; the chain replays | 2,140 cases: no disagreement under P1–P3; under P0 the naive verifier accepts every case the oracle calls verifiable |
| L1 | P0, P1: the shares follow (1 − λ)^{a(W)} | 178 of 180 checks hold; the 2 that fail are explained below |
| L2 | P2: the shares follow (1 − λ)^{a(W_E)}; P2 ≥ P1; the prediction is strictly larger when W_E ≠ W | 88 of 90 hold (see below); P2 ≥ P1 in every cell; strictly larger except at the first holder of Part B, where nothing has been transferred yet |
| L3 | P3_r: the shares follow (1 − λ^r)^{a(W_E)} | 180 of 180 (largest deviation 2.5 standard errors) |
| L4 | without the skeleton, silent acceptance of an incomplete inheritance (exploratory) | none in the 428 cases of P0; the skeleton verifier accepted no incomplete inheritance |
| L5 | the newest rule is the most fragile | the witness sets grow (12, 16, …, 48) and contain one another; in no lineage is the newest rule verifiable without the oldest |
| L6 | the cost of copies (descriptive) | 1.37 payload copies per event with r = 2, 1.73 with r = 3 |

**The checks that fail.** All 150 checks of Part A hold. The 4 checks of L1 and L2 that fail are
cells of Part B at λ = 0.1 whose prediction lies below 1/N (2.7 × 10⁻⁵ and 4 × 10⁻⁶): one surviving
lineage out of 1,000 already exceeds 4 standard errors. They are two events, since P0 and P1 share
their draws and the P2 cells at holders 9 and 10 are the same lineage. The exact two-sided binomial
probabilities are 0.027 and 0.004 ([`exact.py`](exact.py)). Of the 300 checks of one target, one
has an exact probability below 0.01, about what chance gives. The registered test uses a normal
approximation that does not apply to such cells. The registered expression of the standard error
omitted a factor √N; it was corrected after a first run of Part B (DESIGN.md, Changes).

**What a lineage keeps.** Shares of targets whose grounds the tenth holder can still verify:

| λ | Targets | P1 | P2 | P3_2 | P3_3 |
|---|---|---|---|---|---|
| 0.001 | governing events (A) | 0.93 | 0.94 | 1.00 | 1.00 |
| 0.001 | results (A) | 0.59 | 0.83 | 1.00 | 1.00 |
| 0.01 | governing events (A) | 0.60 | 0.61 | 0.99 | 1.00 |
| 0.01 | results (A) | 0.07 | 0.25 | 0.98 | 1.00 |
| 0.01 | newest rule of the chain (B) | 0.06 | 0.28 | 0.99 | 1.00 |
| 0.1 | governing events (A) | 0.04 | 0.04 | 0.62 | 0.95 |
| 0.1 | results (A) | 0.00 | 0.00 | 0.25 | 0.83 |

- **Without repair** verifiability falls geometrically with the number of transfers and with the size
  of the witness set. A result, whose grounds span most of its record, is lost long before a
  governing event.
- **Recomputation** helps where the witness set is mostly derived (results), and hardly at all where
  it is mostly specifications (governing events).
- **Recording the evidence again** turns the loss per transfer from λ into λ^r. With r = 2 the
  grounds of almost every target survive ten transfers at λ = 0.01.
- **The newest rule is the most fragile.** Its grounds include those of every earlier rule, and the
  oldest of them have been copied most often.

## What the study does not claim

Losses are independent and the skeleton is not lost. Holders keep, verify and pass on the record;
they do not execute on a record with gaps. The levels depend on λ, r and G; the claims are the form
of the dependence and the order of the policies.
