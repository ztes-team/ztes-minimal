# Inheritance across a new beginning: design (registered before the first run)

Registered on 23 December 2026, before any result of this study was computed. A later change to the
design is recorded below, under "Changes", with its date and reason.

## 1. The question

A successor may keep only part of a record: a pruned or archived record, or a record moved to
another substrate. Which part must it keep so that an admission t, and the admissions its grounds
depend on, can still be replayed (R2)? And can the successor tell, from what it keeps, that the part
is enough?

Version 8 of the base paper answers in §6.9 with three statements, which this study executes:

- **Lemma 8 (replay from an inherited witness set).** Let the reads of every admission be
  selected by coordinates: by address, the latest admission of a declared lineage, or all of them.
  The read set of an admission is what its realization, its criterion and its version lookup read.
  A witness set of t contains t and the read set of each of its members. If an inheritance S
  contains a witness set of t, gapped replay on C|S reproduces every admission of the set.
- **Counterexample 6 (inheritance without the skeleton).** Two valid records can give the same
  inherited events while t tested different evidence: an omitted latest reading looks like one that
  never existed. Gapped replay passes on both.
- **Corollary 11 (regeneration from the skeleton and the evidence).** The skeleton (the coordinates of
  every event; in ZTES Minimal they carry the hash links) and the payloads of the specification and
  boundary events of a witness set suffice: every internal payload is recomputed in record order and
  authenticated by the skeleton.

## 2. Terms in ZTES Minimal

- **Read set** of an event (`inherit.Layout.reads`):
  - a specification event: every earlier version of its lineage and, for an ontology, the active
    criterion it is bound to (what `τ_root` reads);
  - an execution event: the events that admitted its ontology and criterion; for each binding of
    both, `last` and `first` without a filter read one event, `exists` one candidate, and every other
    select (`all`, `count`, `one`, `map`, filters, windows, frozen values) every event of the
    lineages before it; `requires` reads every event of its lineages; and what `τ_root` reads for
    each specification it carries.
  This is conservative for the selects that need values or counts. It gives a witness set, possibly
  larger than the least one.
- **Witness set** `W(t)`: the least closure of {t} under read sets, with the latest candidate for an
  existence read not already satisfied.
- **Inheritance** S: a set of positions. C|S keeps the events of S at their positions.
- **Gapped replay**: every check of `ztes/substrate/replay.py` except the position and the hash link.
- **Verifiers**: the *skeleton verifier* holds the coordinates of all events and the payloads of S,
  and refuses when a read it can see from the coordinates is not in S; the *naive verifier* holds
  the events of S only and follows the reads it can see; *recomputation* adds to the skeleton
  verifier the recomputation of internal payloads, authenticated by the hash link that the next
  coordinate (or the head) records.

## 3. Records

Fixed before the run:

- every system of `examples/` that runs offline (no LLM, GPU or quantum service), executed under
  the agenda on a record in memory, except the four `native` folders of `examples/computability`,
  whose records are the archived ones below: 26 systems;
- the archived records of `examples/computability`: Goldbach (4), structural memoization (13),
  factorization patterns (4): 21 records;
- `examples/inheritance/witness` is used only for H4.

## 4. Targets

In every record:

- **T-gov**: every governing event (a specification version after the first, or an execution event
  that carries specifications): the change with which a new regime begins;
- **T-res**: the last execution event of an abstraction other than the KPI `profile`: the result.

## 5. Hypotheses

- **H0 (sanity).** Every record passes full replay, and gapped replay of the whole record.
- **H1 (Proposition).** For every target t, with S = W(t), the skeleton verifier and the naive
  verifier accept t.
- **H2 (Corollary).** For every target t, the skeleton verifier with recomputation accepts t from the
  payloads of the specification, boundary and genesis events of W(t) alone; every recomputed payload
  equals the recorded one.
- **H3 (the skeleton is needed; exploratory for the naive verifier).** For every target t and every
  k in W(t) other than t, with S = W(t) minus k: the skeleton verifier refuses (expected for every
  case); the naive verifier accepts in some cases (a false acceptance: it accepts an inheritance
  that lacks evidence the admission read). Its rate is reported per record; no rate is predicted.
- **H4 (the counterexample, executed).** In `examples/inheritance/witness`, two valid records C and
  C′ (Section 1 of its DESIGN.md) give, with position 8 omitted, the same inherited events except
  the hash link of `target`; the naive verifier accepts `target` on both; the skeleton verifier
  accepts C′ and refuses C; `target` read the reading 3 in C and the reading 1 in C′.
- **H5 (descriptive).** The size of W(t) as a share of the record, and its composition
  (specifications, boundary events, internal events), for T-gov and T-res, per record. No value is
  predicted.

## 6. Outputs

`run.py` writes `results/records.json` (one row per record), `results/targets.json` (one row per
target), `results/h4.json` and `results/summary.json`, with `results/SHA256SUMS.txt`. `run.py
--check` recomputes everything and compares it with the stored results.

## Changes

- **23 December 2026, before the first run.** H3 tests at most 30 deletions per target, a sample
  drawn with `random.Random(f"H3|{record}|{t}")` from the members of W(t) other than t (all of them
  when there are at most 30). Reason: the largest witness sets have up to 1,009 members, and one
  verification of the largest records takes up to four seconds, so every single deletion of every
  target would take hours.
- **23 December 2026, after the run.** `corpus.py` lists the 26 systems by name instead of finding
  them in `examples/`, so that the systems added later (`examples/passage`) do not enter the corpus.
  The list is the one the run used; `run.py --check` reproduces every stored result.
- **24 December 2026, a change of citation only; the question, the hypotheses, the predictions and the results are unchanged.** The statements are cited from version 8 of the base
  paper (all versions: https://doi.org/10.5281/zenodo.20474341), §6.9: Lemma 8, Counterexample 6 and Corollary 11.

