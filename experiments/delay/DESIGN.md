# Delay is latency: design (registered before the first run)

Registered on 31 December 2026, before any code of this study was written or run. A later change to
the design is recorded below, under "Changes", with its date and reason.

Study X32 continues the shared numbering of the registered studies of the ZTES team
([map](../../docs/map.md#repositories)). Section and theorem numbers refer to version 8 of the base
paper (all versions: https://doi.org/10.5281/zenodo.20474341). Its §5.7 states the results that this
study executes: Definition 15, Lemma 12, Theorem W, Corollary 13 and Counterexample 7.

*Before the registration.* A scratch program in plain Python, without ZTES, simulated 300 random
networks of lineages that wait for named inputs (6,000 runs with copies that lag, reorder and
repeat) and the two withdrawals of Part C. Every run gave the streams of one store, and four of six
orders let both withdrawals through. That program is not part of the study, and P2 and P5 below
expect what it showed.

## 1. The question

S1.1 appends every event to one sequence, and §9.1 realizes the append by one atomic operation. A
distributed database promises less: a write reaches its copies at different times. An event of the
calculus is unique, is written once and is only read afterward, and an input that is missing is
reported as Pending. How much of a common order does the record then need?

1. When do judgments made on different copies have a common Valid order?
2. For which lineages does a delay change only when an event is admitted, and not which event?
3. Where is one writer, or an agreement between writers, still needed?

## 2. The statements

A **distributed record** keeps each lineage as a stream of its own. The event at position j of
lineage β has the address (β, j). A **copy** is a family of finite prefixes of the streams. A worker
makes each judgment on its own copy, which only grows. The **reads** V(e) of an event e are the
copy on which it was judged, restricted to its declared streams, its own stream and the events that
gave its abstraction its versions.

**Lemma 12.** Let E be a finite set of events that contains the reads of each of its members. An
*objection* to e is an event outside V(e) with which the judgment of e fails on every copy within E
that contains V(e) and omits e. Write e′ → e if e′ ∈ V(e), and e → e″ if e″ is an objection to e.
(i) In every Valid order of E in which every event follows its reads, every event precedes its
objections; if → has a cycle, there is no such order. (ii) If, for every e, the judgment of e holds
on every copy within E that contains V(e), omits e and contains no objection to e, and if → is
acyclic, then every linear extension of → is a Valid order of E.

**Theorem W.** Conditions: (W1) an address is written once and never changed, and a copy receives
each stream in its order; (W2) every merge and boundary lineage, and every lineage whose versions
change during the execution, has one writer; the others, whose next candidate is determined by
their declared inputs (§5.3, input stability), may have several; (W3) after the event that gives an
abstraction its first versions, which every event of that abstraction has read, its versions are
changed only by events of its own stream, and the criterion of a lineage with one writer is
persistent: a candidate admitted on a copy stays admissible when the other streams grow; (W4) every
written event eventually enters every copy that declares it, and a persistently enabled attempt is
eventually completed. Then (a) no address receives two contents; (b) the relation "is read by" is
acyclic and each of its linear extensions, over any finite set that contains its reads, is a Valid
order; (c) every determinate lineage has the stream it has in a fair execution over one record with
the same merge and boundary streams and the same governing changes; (d) a longer delay postpones
admissions and changes none of them. Claims (a) and (b) do not use (W4).

**Corollary 13.** An address of a lineage outside W2's first group needs no agreement between its
writers. An address of a merge or boundary lineage with several possible writers does: a write-once
address that each of them may fill with its own candidate solves consensus among them.

**Counterexample 7.** (i) Two withdrawals of 1 from an account that holds 1, each admitted when the
other is absent from the copy, can both be admitted; no order of the two events is Valid. (ii) Two
authorities change the criteria of two abstractions from streams of their own; each abstraction acts
under its old version after it has seen the change of the other. No order of the four events is Valid.

## 3. The model of delay

* **A copy is a ZTES record.** Every worker has its own store and its own instance of Z₀, unchanged,
  and applies Axiom 0 to its abstraction on its copy. There is no shared store and no conditional
  insert between workers.
* **An event travels** as its address, its payload, the versions it names and its reads. A copy takes
  the next event of a stream from any other copy that has it, once it holds the reads of that event.
  The event is then recorded in the copy by Rec, at the next free position there. So the position
  and the hash link differ from copy to copy; the address, the payload and the versions do not.
* **The schedule** is a sequence of steps drawn from a seeded generator. A step is either one attempt
  of a worker whose horizon has changed since its last attempt, or the transfer of one event between
  two copies. The weight of a transfer against an attempt is drawn for each run from 0.05, 0.3, 1
  and 3, so that some runs have copies far behind. A run ends when no step can change any copy.
* **A crash** empties the copy of a worker of a determinate lineage. The worker starts again from the
  initial record and takes the events back from the other copies; an event that had not left the copy
  is lost and must be computed again. The events of merge and boundary lineages are kept by their
  writer.
* **The specifications** of phases 1 and 2 are the common initial record of every copy.

## 4. The parts

**Part A, Lemma 12 without ZTES.** Every instance with four events in four streams: each event may
have read, or not, each event written before it; each event it has not read may be an objection to
it, or not (3⁶·2⁶ = 46,656 instances). For each instance the program tests all 24 orders and compares
the orders that are Valid and keep reads before their readers with the linear extensions of →. A
control uses judgments with *joint* objections, which fail only when two unread events both precede:
there the hypothesis of (ii) fails.

**Part B, systems on ZTES Minimal.** Each system runs once under the agenda and 40 times over copies,
20 runs with one worker for every lineage and 20 with two workers for every determinate lineage and
crashes. After a run the program replays every copy, compares the streams of all copies with one
another and with those of the agenda, and collects every content ever written at each address.

| Group | Systems |
|---|---|
| determinate, with boundary streams where the system has them | `examples/factorization`, `examples/payment`, `examples/inheritance/witness`, `examples/passage/rhythm`, `experiments/e1-loop/while-do`, `experiments/e2-end/iteration`, `experiments/e4-demand/sparse`, `experiments/e4-demand/cycle` |
| new abstractions born from the events of others | `experiments/e6-decomposition/split-witness-full` |
| resolved by the context it finds (D1) | `examples/prime-witnesses` |
| a merge whose criterion reads the interleaving again | `examples/passage/snapshot` |
| no merge, outside Principle R | `examples/passage/direct` |
| a merge that names what it has taken | `systems/snapshot-named` (new) |

**Part C, small systems, every schedule.** The program follows every sequence of steps of four new
systems and collects every final set of events:

* `systems/withdrawal-absence`: `p` and `q`, each admitted when the other is not recorded;
* `systems/withdrawal-merge`: requests of both, a `teller` that takes them one by one, and `p` and
  `q`, admitted when their request is among the first HOLDS = 1 taken;
* `systems/change-foreign`: `authority_1` carries version 2 of the criterion of `a`, `authority_2`
  that of `b`; version 1 of `a` admits an act after an event of `authority_2`, version 1 of `b` after
  an event of `authority_1`, and version 2 of each admits nothing;
* `systems/change-own`: the same, but each authority only states the change, and `a` and `b` carry
  their own next version in an event of their own stream.

For every final set the program tests all orders of its events by replay and compares the result with
the relation →, computed from its definition by judging each event on every copy within the set. It
also runs `withdrawal-merge` with two workers for `teller`.

## 5. Predictions

* **P1 (Part A).** In every instance the Valid orders that keep reads before their readers are exactly
  the linear extensions of →; there is one if and only if → is acyclic. In the control at least one
  instance has an acyclic → and no Valid order.
* **P2 (Part B, determinate systems and `split-witness-full`).** In every run every copy replays in
  full, all copies hold the same streams, these are the streams of the agenda, and no address is ever
  written with two contents, also with two workers and crashes.
* **P3 (Part B).** For at least one of these systems two copies of one run hold the same events in
  different orders.
* **P4 (Part B, the other systems).** `prime-witnesses`: every judgment replays on every copy, the
  copies of one run agree, and the stream of `goldbach` differs between runs. `snapshot` and
  `direct`: every judgment replays on the copy of the writer of `merge`, and of `passage` for
  `direct`; in some run a judgment fails on another copy. `snapshot-named`: every judgment replays on
  every copy.
* **P5 (withdrawals).** `withdrawal-absence`: six sequences of steps, four of which admit both; for
  these there is no Valid order. `withdrawal-merge`: in every sequence exactly one of `p` and `q` is
  admitted, the one that the first event of `teller` names, and every linear extension of the reads
  is Valid.
* **P6 (changes of versions).** `change-foreign`: some final sets hold an act of `a` and an act of `b`,
  each under version 1 with the other's authority read; these and only these have no Valid order.
  `change-own`: every linear extension of the reads is Valid for every final set.
* **P7 (two writers of a merge).** With two workers for `teller` some sequence writes two contents at
  one address of `teller`. With two workers for `p` none does.
* **P8 (Part C).** For every final set of the four systems, a Valid order that keeps reads before
  their readers exists if and only if → is acyclic.

P1 and P8 test Lemma 12, P2, P3 and P6 Theorem W, P4 its condition on the criterion of a merge, P7
Corollary 13 and P5 with P6 Counterexample 7. The theorem is proved in the paper; the study tests that
the program satisfies its conditions and that each condition is needed where the paper says so.

## 6. What the study does not show

It runs in one process, and a copy is lost or late only as the model above says. Corrupted messages,
false senders and a real distributed store are not modeled. The delay is a number of steps, not a
time.

## 7. Files

`copies.py` (the copies, the transfer and the schedules), `order.py` (Lemma 12), `run.py`, `systems/`,
`results/`.

## Changes

* **31 December 2026, before any run of Part C.** A fifth system, `systems/withdrawal-agreement`, and
  prediction P9. Reason: two abstractions that want one resource need no single writer if both are
  known and each first records what it wants. Each then waits for both entries and applies one rule to
  them, so the decision is determined by its inputs. Corollary 13 states this as its last part: *if the
  contenders for a resource are known and each records a claim or a pass, a fixed rule over these
  entries is a determinate lineage; it needs no agreement protocol, and its price is the wait for the
  slowest entry.*
  * The system: `claim_p` and `claim_q` record one entry each, `{"wants": true}` or `{"wants": false}`; `p`
    and `q` wait for both entries, and the first HOLDS = 1 of those that want, in the order p, q, are
    admitted. All four lineages are determinate, so every one of them may have two workers.
  * **P9.** With both wanting, in every sequence of steps `p` alone is admitted; with only `q` wanting, `q`
    alone; no address receives two contents with two workers for every lineage; every linear extension
    of the reads is Valid. If `claim_q` never records its entry, nothing is admitted: the withdrawal of
    `p` stays Pending.
* **31 December 2026, after a first trial of `copies.py`** (one seed per system, no result kept). The list
  of possible transfers is updated after each step instead of being computed again, because
  `split-witness-full` with its 80 copies took ten minutes. The set of schedules is the same.
