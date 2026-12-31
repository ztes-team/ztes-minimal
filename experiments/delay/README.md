# Delay is latency: a record kept in copies (X32)

Every abstraction works on a copy of its own, copies lag, and no store is shared. What does the calculus
still guarantee, and what must a system specify for itself? This study executes §5.7 of the base paper,
*A Calculus of Execution for Interacting Binary Relations*, version 8 (all versions:
https://doi.org/10.5281/zenodo.20474341): Proposition 20, Theorem W, Corollary 13, Counterexample 7 and
Lemma 12.

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run, with the statements, the model of
  delay, the predictions and the changes.
- [`copies.py`](copies.py): the copies, the transfer of events and the schedules.
- [`order.py`](order.py): the replay on the reads, Lemma 12 and the search over every schedule.
- [`run.py`](run.py): the driver. `systems/`: the twelve small systems, written by `systems/generate.py`.

```bash
python experiments/delay/run.py            # about ten minutes; writes results/
python experiments/delay/run.py --check    # computes everything again and compares
python experiments/delay/run.py --fast     # half a minute: fewer schedules, all predictions
```

## The calculus on copies

Each worker is the unchanged Z₀ on a store of its own. An event travels as its address (lineage, position in
the lineage), its payload, the versions it names and its reads; the copy that takes it records it at its own
next free position. No insert is conditional between two workers.

| | Runs | Result |
|---|---|---|
| nine systems whose results are determined by their inputs | 323, with random delays; 160 of them with two workers for each such lineage and up to five crashes | all copies end with the streams of one shared store; no address receives two contents; in 239 runs two copies hold the same events in different orders |
| four systems that resolve a candidate against what they find, or read the latest state | 160 | every event replays on its reads. A judgment of the *latest* state fails on another copy in 40 of 40 runs of `examples/passage/snapshot` and 29 of 40 of `examples/passage/direct`; the same merge, once it names its reads ([`snapshot-named`](systems/snapshot-named/DESIGN.md)), replays on every copy |

In all 483 runs each of the 41,934 events replays on its reads. A missing event is Not Yet: attempts on the
determinate systems ended there, or at a refusal, 46,259 times, and no stream changed.

**A change of versions belongs to the stream it governs.** When an event of another stream changes the
criterion of an abstraction ([`change-foreign`](systems/change-foreign/DESIGN.md)), 68 of 304 sequences of steps end in a set of
events that has no Valid order. When each abstraction carries its next version in its own stream
([`change-own`](systems/change-own/DESIGN.md)), every order that keeps the reads is Valid in all 1,782 sequences.

## The rule of a system: one account, three specifications

An account holds 1, and `p` and `q` each want 1. A resource is not a primitive of the calculus. With no
specification for the account ([`withdrawal-open`](systems/withdrawal-open/DESIGN.md)) both withdrawals are admitted in four of six
sequences, and both admissions are correct: each names what it has read. The rule of the account has to be
specified. Three ways, on the same Z₀, over every sequence of steps:

| Specification | System | Sequences | Outcome | Price |
|---|---|---|---|---|
| (1) the account is an abstraction whose stream orders the requests | [`withdrawal-account`](systems/withdrawal-account/DESIGN.md) | 3,866,440 | one withdrawal, the first in the stream of `account` | the claims pass through one stream, named by its one writer |
| (2) both contenders record a claim or a pass; one rule over both entries | [`withdrawal-agreement`](systems/withdrawal-agreement/DESIGN.md) | 132 | always the same withdrawal, also with two workers for every lineage | the wait for the slower entry; if it never comes, nothing is admitted ([`silent`](systems/withdrawal-agreement-silent/DESIGN.md)); a [pass](systems/withdrawal-agreement-pass/DESIGN.md) lets the other through |
| (3) both are admitted and one is compensated | [`withdrawal-compensation`](systems/withdrawal-compensation/DESIGN.md) | 108 | a compensation in exactly the 104 sequences that admit both, always the same one | the rule is broken until the compensation |

**Replacing a worker needs no agreement** (Corollary 13). In [`withdrawal-successor`](systems/withdrawal-successor/DESIGN.md)
`account_2` takes over from `account_1` while `account_1` may still write; nobody establishes whether it has stopped. Each
writes a stream of its own, so no address is written by both, and every order that keeps the reads is Valid. The system
has 93,158 states. At every end where both accounts have let a withdrawal through, `refund` has compensated the one that
`account_1` did not enter, so one withdrawal counts. If `account_1` never writes
([`stopped`](systems/withdrawal-successor-stopped/DESIGN.md)), one withdrawal is admitted through `account_2` and nothing
is compensated. Two workers that write *one* stream under one name can put two contents at one address; that is why a
stream is named by its writer (W2).

[`withdrawal-latest`](systems/withdrawal-latest/DESIGN.md) reads the latest state instead of naming its reads. When both of its withdrawals are
admitted, no order of the two is Valid: the decisions could not have been made over one store (Lemma 12). The
relation of Lemma 12, computed from its definition, agrees with a search through all orders on every final set
of these systems and on all 46,656 abstract instances with four events.

## Files

`results/lemma12.json`, `results/copies.json` (one row per run), `results/small.json` (every final set of the
small systems), `results/summary.json` (the predictions), `results/SHA256SUMS.txt`.
