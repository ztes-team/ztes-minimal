# Synchronized passage: design (registered before the first run)

Registered on 23 December 2026, before any result of this study was computed. A later change to the
design is recorded below, under "Changes", with its date and reason.

## 1. The question

n members each report presence on their own lineage. A passage is to be admitted once, when all
members are present together. Coincidence of n streams is an observation across streams, so under
Principle R it must first be recorded by a merge abstraction, and the passage reads the merge.
Version 8 of the base paper states, in Corollary 10 of §6.9 (synchronized passage), whose proof rests
on Theorem K and Corollaries 7 and 8:

- **(a) determinacy.** For fixed versions, two fair executions with the same named merge stream have
  the same passage stream. Different passages imply different merge streams (or boundary streams,
  or governing changes): the nondeterminism of the passage lies in the merge.
- **(b) fairness.** Once the merge stream contains a complete round, the passage is persistently
  enabled, and every fair execution admits it.
- **(c) genericity.** In a coded fixed regime where the passage stays reachable from every prefix,
  the executions that never pass form a meager set (𝔚).

Genericity says nothing about how long a complete round takes. This study executes (a) and (b) on
ZTES Minimal, shows what goes wrong without a merge, and measures the waiting time.

## 2. Systems (examples/passage)

Four members, each a boundary abstraction with its own random source (seeds 101 to 104), at most
K = 12 reports, a report present when its draw is below P = 7 of 10 (p = 0.7). The passage passes
once. Three regulators:

- **direct**: the passage reads the latest report of every member itself (no merge; outside
  Principle R); its candidate names the reports it read (their counts);
- **snapshot**: a merge records, after each new report, the members whose latest report is present;
  the merge reads the interleaving of the reports; the passage passes at the first complete round;
- **rhythm**: a merge with a common rhythm: round r pairs the r-th report of every member; the merge
  reads named prefixes of the member streams; the passage passes at the first complete round.

## 3. Part A: executions on ZTES Minimal

For each system: one run under the agenda, and 30 runs by workers (one Z₀ per abstraction, each
pausing for a random time before every invocation, seeds 1 to 30), as in `experiments/run.py`.
Every record is replayed (R2).

- **A0 (sanity).** Every record passes R2. In every run each member's stream is the same (its
  source is fixed).
- **A1 (Corollary (a), rhythm).** The merge stream and the passage are the same in all 31 runs.
- **A2 (Corollary (a), snapshot).** The passage is a function of the merge stream: no two runs with
  the same merge stream have different passages. The number of distinct merge streams and passages
  is reported (no value predicted).
- **A3 (outside Principle R, direct; exploratory).** The member streams are the same in all runs;
  the number of distinct passages is reported. More than one would show a passage that depends on
  the serialization while every recorded stream it reads, taken as a stream, is the same.
- **A4 (Corollary (b)).** In every run of snapshot and rhythm whose merge stream contains a complete
  round, the passage is admitted.

## 4. Part B: waiting time (oracle)

The rhythm merge in plain Python (numpy), with round r complete when the r-th report of every member
is present. Two kinds of member:

- **memoryless**: each report is present with probability p, independently;
- **holding**: a member that has been present stays present (once a member joins, it holds).

Cells: n ∈ {2, 4, 8, 16}, p ∈ {0.5, 0.7, 0.9}; 2,000 runs per cell and kind; horizon 2²⁰ rounds;
seed `sha256("X2|kind|n|p")`. Measured: the round of the first complete round, P(passage within the
horizon).

- **B1.** Memoryless: the mean is within four standard errors of p^(−n) in every cell.
- **B2.** Holding: the mean is within four standard errors of E[max of n geometric waits]
  = Σ_{k≥0} (1 − (1 − (1 − p)^k)^n).
- **B3.** Every run passes within the horizon.

## 5. Outputs

`run.py` writes `results/ztes.json`, `results/oracle.json` and `results/summary.json`, with
`results/SHA256SUMS.txt`. `run.py --check` recomputes the oracle and the agenda runs and compares
them with the stored results; the runs by workers are recomputed only with `--workers`.

## Changes

- **24 December 2026, a change of citation only; the question, the hypotheses, the predictions and the results are unchanged.** The statements are cited from version 8 of the base
  paper (all versions: https://doi.org/10.5281/zenodo.20474341), Corollary 10 of §6.9.
