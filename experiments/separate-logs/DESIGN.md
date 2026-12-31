# Replay from separate logs: design (registered before the first run)

Registered on 31 December 2026, before any code of this study was written or run. A later change to
the design is recorded below, under "Changes", with its date and reason.

Study X33 continues the shared numbering of the registered studies of the ZTES team
([map](../../docs/map.md#repositories)). Section and theorem numbers refer to version 8 of the base
paper (all versions: https://doi.org/10.5281/zenodo.20474341). It executes Corollary 12 (§6.9) and the
two remarks of the paper that count evidence of order: "A rule as governance or as data" (§4.2.7) and
"Equality in the reduct" (§4.3.4). The full theory of such evidence, for payments on a blockchain, is
in OEE Blockchain.

## 1. The question

A verifier receives the complete log of every lineage, each in its own order, but not how the logs
interleave. Which facts of order does it need to judge one admission again?

**Corollary 12.** Let C be Valid, and let the realization and the criterion of the admission at
position k satisfy Principle R and factor through a visibility map as in Lemma 6. Let the
declarations of each binding that i_k uses form one stream. A verifier who holds cand(e_k) and these
complete streams, and learns which events of each precede e_k, recovers the versions in force and the
inputs of the criterion, and the criterion returns true on them. Two comparisons with e_k per stream
suffice.

## 2. The parts

**Part A, every admission of the corpus.** The records are the 47 records of study X1
([corpus](../inheritance/corpus.py)). For every execution event e_k the program

1. takes the streams that the active criterion declares, the stream of e_k's own abstraction if it is
   declared, and the stream of the versions of that criterion;
2. cuts each stream at e_k, that is, keeps its events before e_k;
3. joins the cut streams in three orders that ignore the record: stream after stream in the order of
   the declaration, stream after stream in the reverse order, and a random interleaving from a seeded
   generator, each with the events of one stream in their order;
4. checks that the version in force on the joined record is the one that e_k names, and judges cand(e_k)
   there.

An event is *in the scope* of the corollary if its criterion reads no order between streams. The program
decides this from the specification alone: a binding that takes "last", "first", "all" or "map" from
more than one lineage reads such an order; "count", "exists" and "one" do not. It counts the comparisons
used: for each stream one with the last event before e_k and one with the first event after it, where
they exist.

**Part B, the cut matters.** For every event in the scope and every declared stream of another lineage
the program moves the cut by one event, earlier and later, and judges again. It counts the verdicts
that change.

**Part C, how few comparisons.** Three small systems, executed on ZTES Minimal in every order of their
input events:

* `systems/consent`: a stream `consent` with a grant and a renewal, and a payment that needs a consent;
* `systems/terms-governed`: the criterion of `payment` has version 1, which needs a consent of the first
  party, and version 2, carried by an event of `governor`, which also needs a consent of the second
  party and no objection of record from it, given as its last entry;
* `systems/terms-data`: the same payment under one criterion, which reads the number of published terms
  from the stream `terms` and applies the rule of that version.

A comparison states, for one event of another stream, whether it precedes the payment. For every
execution in which the payment is admitted, the program finds by exhaustive search over the sets of
true comparisons, given the complete streams:

* a: the least number that determines the verdict;
* b: the least number that determines the versions in force and the inputs that the active criterion
  declares;
* for each certificate of a comparisons, the number that must be added to determine what b determines.

## 3. Predictions

* **P1 (Part A).** For every event in the scope, in each of the three orders, the version in force is the
  one the event names and the criterion returns true. Every criterion of the corpus outside the scope is
  listed with the number of its events on which the verdict changes in some order; no number is predicted.
* **P2 (Part A).** At most two comparisons per declared stream are used for every event.
* **P3 (Part B).** Some verdicts change when a cut moves: the evidence of order is needed.
* **P4 (Part C, `consent`).** For a payment after the grant and the renewal, a = 1 with two certificates,
  the place of the grant and the place of the renewal; b = 1; the certificate with the renewal needs
  nothing more and the certificate with the grant one comparison more.
* **P5 (Part C, terms).** For a payment after the change of terms, b is the same in both designs. For a
  payment before it, b is larger in `terms-data`, by the comparisons for the streams that only version 2
  reads: one for every such stream with one cut to fix, and none for a stream without events.

Corollary 12 is proved in the paper; the study tests that the specifications of the examples satisfy its
conditions and counts what the evidence costs.

## 4. Files

`run.py`, `systems/`, `results/`.

## Changes

* **31 December 2026, before the first run.** P5 made exact. The second party of the two systems records two
  entries, a consent and then an objection. A cut at an end of its stream takes one comparison and a cut between
  the two entries takes two, so for a payment before the change b in `terms-data` exceeds b in
  `terms-governed` by one or two.
* **31 December 2026, after the first run.** Measurement correction for Parts A and B.
  The original driver counted every failure to return true after a cut shift as a changed verdict.
  The corrected driver counts only Boolean false for P3 and reports failed evaluations separately.
  Part A now reports scoped comparison counts alongside the totals for the entire corpus. The corpus,
  controls, Part C targets and predictions P1–P5 are unchanged. Commit
  `3716f38b3ccc9ca3b2527c787b91203ccb19ebf5` preserves the original driver, results and checksums.
  The [study report](README.md) describes the correction and distinguishes the comparison targets.
* **31 December 2026, after the runs, the criterion taken from the log.** The driver now selects the
  criterion directly from the declaration log and checks its address separately against the
  recorded reference. It requires a strictly earlier declaration and excludes declarations
  carried by the target itself from its adjacent-entry certificate. The original positions
  supply the reference cuts. The counts measure certificate sizes. The [study report](README.md)
  gives the scope of the three joins. No prediction or archived measurement changes.
