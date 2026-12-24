# A lineage of successors: design (registered before the first run)

Registered on 23 December 2026, before any result of this study was computed. A later change to the
design is recorded below, under "Changes", with its date and reason.

## 1. The question

Section 6.9 of the base paper (version 8; all versions: https://doi.org/10.5281/zenodo.20474341) states what one
successor must keep to verify the grounds of an admission t: a witness set of t (Lemma 8), and,
with the skeleton, only the payloads of its specification and boundary events (Corollary 11). Its
open problem "Successive inheritance" (§10.3) asks what happens across many successors.

This study executes that question for a lineage of holders, each of which receives the record from
its predecessor over a lossy channel. How long can the holders verify the grounds of the admissions
they inherit, and what preserves that ability? It checks property MG4 of the companion paper on
migrations: under lossy inheritance verifiability falls over generations unless the witnesses are
recorded again.

## 2. The model of a lineage

Fixed before the run:

- **Transfers.** Holder 0 holds the whole record C. Holder h + 1 receives from holder h every copy
  of a payload that holder h holds; each copy is lost in the transfer independently, with
  probability λ ∈ {0.001, 0.01, 0.1}. A lineage has G = 10 transfers (holders 1 to 10).
- **The skeleton** (the coordinates of every event, which in ZTES Minimal carry the hash links) is
  passed without loss under P1–P3; it is small. Under P0 a lost event loses its coordinate with its
  payload.
- **An archival lineage.** Holders keep, verify and pass on the record; they do not execute on a
  record with gaps. In Part B each generation produces its own segment on a complete working copy;
  the losses concern what it passes on.

**Policies** (what a holder does before it passes the record on):

- **P0, copy:** passes on what it holds; verifies with the naive verifier (no skeleton).
- **P1, skeleton:** passes on the skeleton and the payloads it holds; verifies with the skeleton
  verifier; repairs nothing.
- **P2, skeleton and recomputation:** as P1, and on receipt recomputes, in record order, every
  missing internal payload whose reads it holds (Corollary 11). Only the payloads of specification,
  boundary and genesis events (the evidence) can then be lost for good.
- **P3_r, skeleton, recomputation and recording again:** as P2, and keeps r ∈ {2, 3} copies of
  every evidence payload of the witness sets of the targets of the record; on receipt it restores r
  copies from any surviving one. Every copy is authenticated by the commitment of the skeleton
  (the content-derived address). An evidence payload is lost in one transfer only if all r copies
  are lost.

## 3. Records and targets

- **Part A (fixed records):** the 47 records and 114 targets of the inheritance study
  (`experiments/inheritance`, its `corpus.py`): 67 governing events (T-gov) and 47 results (T-res).
  Holder 0 holds the whole record.
- **Part B (a growing lineage):** the system `examples/lineage/chain`, with G = 10 generations.
  - Generation h records a boundary observation o_h, a result ρ_h judged by the rule in force, an
    anticipation a_h, and a governing event γ_{h+1} of the steward, which reads a_h and carries the
    next versions of the rule (the criterion and the ontology of `result`).
  - The genesis (phases 1 and 2) and the segment of generation 1 belong to holder 1; holder h adds
    the segment of generation h, complete, to what it received. At holder g an event of generation h
    has passed g − h transfers.
  - Targets at holder g: the oldest governing event γ_2 and the newest one γ_{g+1}.

## 4. Two instruments

- **The oracle** (plain Python, with numpy, on positions): simulates N = 1,000 lineages per cell
  (record or part, target, policy, λ, r), seeded with `numpy.random.default_rng` from a string of
  the cell, at the level of single copies, with recomputation through the read sets of
  `inherit.Layout.reads`. Its verdict at holder g is W(t) ⊆ S_g, where S_g is what holder g holds
  after recomputation (no witness set in Part A uses an existence read; Part B is checked for the
  same). Its exact predictions are:
  - P0 and P1: V_g = (1 − λ)^{a(W)};
  - P2: V_g = (1 − λ)^{a(W_E)};
  - P3_r: V_g = (1 − λ^r)^{a(W_E)};

  where W = W(t), W_E its evidence, and a(X) the sum, over the events of X, of the transfers each has
  passed: g · |X| in Part A.
- **ZTES** (the verifiers of `experiments/inheritance/inherit.py`): verifies t on C|S_g with the
  verifier of the policy: naive (P0), skeleton (P1), skeleton with recomputation from the payloads
  held (P2, P3_r).
  - Part A: for every record, its first T-gov (when it has one) and its T-res; every policy; λ =
    0.01; the first lineage of the cell; holders g ∈ {1, 10}.
  - Part B: every holder, both targets, every policy and λ, the first five lineages.

## 5. Hypotheses

- **L0 (docking).**
  - The system `chain` passes full replay.
  - In every case of the ZTES sample under P1–P3, ZTES and the oracle give the same verdict.
  - Under P0 the naive verifier accepts every case the oracle calls verifiable.
- **L1 (decline without repair).** Under P0 and P1, for every part, λ and holder g, the mean share
  of verifiable targets lies within 4 standard errors of the mean prediction (1 − λ)^{a(W)}, the
  standard error being √(Σ p_i(1 − p_i)) / (N · T) over the T targets with predictions p_i.
  Verifiability therefore falls geometrically with g.
- **L2 (recomputation narrows what can be lost).** Under P2 the same holds with (1 − λ)^{a(W_E)}.
  For every target and holder the share is at least the share under P1, and its prediction is
  strictly larger whenever W_E ≠ W.
- **L3 (recording again).** Under P3_r the same holds with (1 − λ^r)^{a(W_E)}: the loss per
  transfer falls from λ to λ^r.
- **L4 (silent errors without the skeleton; exploratory).** In the ZTES sample, under P0, the naive
  verifier accepts some inheritances that lack part of W(t); for each, it is reported whether an
  event of W(t) reads, on the inherited record, inputs other than those at admission (as
  `experiments/inheritance/acceptances.py` does). Their number is reported; none is predicted.
  Under P1–P3 the skeleton verifier accepts no inheritance that lacks part of W(t) (Corollary 11).
- **L5 (depth of a lineage, Part B).**
  - |W(γ_h)| strictly increases with h.
  - At every holder and in every lineage, if the newest governing event γ_{g+1} is verifiable, so
    is γ_2, because W(γ_{g+1}) ⊇ W(γ_2): the newest rule is the most fragile.
- **L6 (cost; descriptive).** For every policy, the copies and payload bytes held per holder,
  relative to the record. No value is predicted.

## 6. Outputs

`run.py` writes `results/oracle.json` (one row per cell and holder), `results/ztes.json` (one row
per verified case), `results/chain.json` (the witness sets of Part B) and `results/summary.json`,
with `results/SHA256SUMS.txt`. `run.py --check` computes everything again and compares it with the
stored results.

## 7. What the study does not claim

Losses are independent; the skeleton is not lost; holders do not execute on records with gaps. The
levels depend on λ, r and G. The study claims the form of the dependence (the predictions of
Section 4) and the order of the policies, not particular levels.

## Changes

- **23 December 2026, before the first run.** Four precisions of how the instruments run, decided
  while writing `run.py`:
  1. For the shares, the oracle simulates only the positions of W(t). No witness set uses an
     existence read, so the verdict W(t) ⊆ S_g depends on nothing else, and recomputation within
     W(t) needs only W(t), which is closed under reads. The ZTES sample instead uses one lineage of
     the whole record per case, seeded from the string of its case, so that the naive verifier sees
     what a holder would hold outside W(t).
  2. For one target (Part A) or one part (Part B) and one λ, the policies share the loss draws of the
     first copy of each payload (common random numbers). P2 then holds at least what P1 holds,
     lineage by lineage, and the comparison of L2 carries no sampling noise. The further copies of
     P3_r have draws of their own.
  3. In Part B both targets are evaluated on the same lineages, so that L5 compares them lineage by
     lineage. L1–L3 are therefore checked for each target of Part B separately (T = 1). A check
     whose predictions are all 0 or 1 (standard error 0) requires equality.
  4. Under P2 and P3_r, ZTES receives the payloads that survived the last transfer and recomputes
     the rest itself; the verdict of the oracle uses what the holder holds after its own
     recomputation.
- **23 December 2026, after a first run of Part B.** The standard error registered in L1 omits a
  factor √N. For T targets with N lineages each, the standard error of the mean share is
  √(Σ p_i(1 − p_i) / N) / T. With the registered expression every check of Part B failed although
  the observed shares lay close to the predictions (for example 0.782 against 0.777 for the newest
  rule at λ = 0.001 and g = 10, P0). The corrected expression is used for every check; nothing else
  was changed.
- **24 December 2026, a change of citation only; the question, the hypotheses, the predictions and the results are unchanged.** The base paper is cited by version 8 (all versions:
  https://doi.org/10.5281/zenodo.20474341), whose labels from version 7 are unchanged.
