# Delay is latency: design (registered before the first run)

Registered on 31 December 2026 (commit 317cbbb), before any code of this study was written or run.
Later changes are listed below, under "Changes", with their date and reason; Parts C and D had not
been run when they were made.

Study X32 continues the shared numbering of the registered studies of the ZTES team
([map](../../docs/map.md#repositories)). Section and theorem numbers refer to version 8 of the base
paper (all versions: https://doi.org/10.5281/zenodo.20474341). Its §5.7 states the results that this
study executes: Definition 15, Proposition 20, Theorem W, Corollary 13, Counterexample 7 and Lemma 12.

*Before the registration.* A scratch program in plain Python, without ZTES, simulated 300 random
networks of lineages that wait for named inputs (6,000 runs with copies that lag, reorder and
repeat) and two withdrawals from one account. Every run gave the streams of one store, and four of six
orders let both withdrawals through. That program is not part of the study, and P3 and P6 below
expect what it showed.

## 1. The question

S1.1 appends every event to one sequence, and §9.1 realizes the append by one atomic operation. A
distributed database promises less: a write reaches its copies at different times. An event of the
calculus is unique, is written once and is only read afterward, and an input that is missing is
reported as Pending. The study separates two questions.

1. **The calculus.** What do Axiom 0 and the OEE space guarantee when every abstraction works on a copy
   of its own, and what must the store provide?
2. **The system.** A resource, such as the balance of an account, is not a primitive of the calculus. It is
   represented by an abstraction, and whether a state of it is acceptable is a rule of the system. Which
   specifications keep such a rule when the copies lag?

## 2. The statements

**Definition 15.** A *distributed record* keeps each lineage as a stream of its own. The event at
position j of lineage β has the address (β, j). A *copy* is a family of finite prefixes of the streams.
A worker invokes its abstraction on its copy, which only grows. The *reads* V(e) of an event e are
the prefixes on which it was judged: its declared streams, its own stream and the events that gave its
abstraction its versions. An invocation *names its reads* if the event retains their lengths and its
judgment is evaluated on those prefixes.

**Conditions.** (W1) An address is written once and never changed, and a copy receives each stream in
its order. (W2) A stream is named by its writer: a worker whose next candidate is not
determined by its declared inputs (§5.3, input stability) writes a stream of its own, and a second worker of the
same specification writes a second stream; only a determinate lineage may have several workers. (W3) After the event that gives an abstraction its first versions, which every
event of that abstraction has read, its versions are changed only by events of its own stream. (W4)
Every written event eventually enters every copy that declares it, and a persistently enabled attempt
is eventually completed.

**Proposition 20 (the calculus on copies).** Let every invocation be input-stable or name its reads, and let
(W1) and (W3) hold. The relation "is read by" is acyclic, and over every finite set of events that contains
the reads of its members each of its linear extensions is a Valid record. So R1 and R2 hold, whatever the
delays, and no agreement between workers of different abstractions is used.

**Theorem W (delay is latency).** Under (W1)–(W4) and Principle R, (a) no address receives two contents; (b)
every determinate lineage has the stream it has in a fair execution over one record with the same merge and
boundary streams and the same governing changes; (c) a longer delay postpones its admissions and
changes none of them.

**Corollary 13 (replacement without agreement).** (i) The judgment of every admission is a function of its
recorded candidate and of its reads. In a determinate lineage the candidate is a function of the reads too. An invocation
that lacks an input it needs is Pending. (ii) A worker that replaces another one, whether or not that one has really
stopped, writes a stream of its own. No address is then attempted by both, and every order that respects the reads
of both streams is Valid; no agreement is used. (iii) An abstraction that waits for two given events of these
streams and, if they conflict, compensates one of them by a fixed rule is a determinate lineage, so by Theorem W the
compensation is the same under every delay.

**Counterexample 7 (without W3).** Two authorities change the criteria of two abstractions from streams of
their own; each abstraction acts under its old version after it has seen the change of the other. No order
of the four events is Valid.

**Lemma 12 (decisions that look like decisions over one store).** Let the judgments of a finite set E of
events read the latest state of the copy instead of naming their reads. An *objection* to e is an event
outside V(e) with which the judgment of e fails on every copy within E that contains V(e) and omits e.
Write e′ → e if e′ ∈ V(e), and e → e″ if e″ is an objection to e. (i) In every Valid order of E in which
every event follows its reads, every event precedes its objections; if → has a cycle, there is no such
order. (ii) If, for every e, the judgment of e holds on every copy within E that contains V(e), omits e and
contains no objection to e, and if → is acyclic, then every linear extension of → is a Valid order of E.

**The rules of a system.** Two withdrawals of 1 from an account that holds 1, each admitted without seeing the
other, are two correct admissions. That they break the rule of the account is a statement about the system. The
calculus has no state to synchronize: a state is a function of the recorded context, and an error of the system is
corrected by a further event. The system can (1) represent the account by an abstraction whose stream orders the claims, (2) let known
contenders record a claim or a pass and apply a fixed rule to these entries, or (3) admit both and
compensate. The calculus and the store are the same in all three.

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
  is lost and must be computed again. The events of the other lineages are kept by their writer.
* **The specifications** of phases 1 and 2 are the common initial record of every copy.
* **Two replays.** The replay *of a copy* is the ordinary replay of ZTES: every event is judged again on
  the whole prefix before it in that copy. The replay *on the reads* judges every event on a record built
  from its reads alone.

## 4. The parts

**Part A, Lemma 12 without ZTES.** Every instance with four events in four streams: each event may
have read, or not, each event written before it; each event it has not read may be an objection to
it, or not (3⁶·2⁶ = 46,656 instances). For each instance the program tests all 24 orders and compares
the orders that are Valid and keep reads before their readers with the linear extensions of →. A
control uses judgments with *joint* objections, which fail only when two unread events both precede:
there the hypothesis of (ii) fails.

**Part B, systems on ZTES Minimal.** Each system runs once under the agenda and 40 times over copies,
20 runs with one worker for every lineage and 20 with two workers for every determinate lineage and
crashes (`split-witness-full`, which needs 80 copies: 3 and 0). After a run the program replays every
copy, replays every event on its reads, compares the streams of all copies with one another and with
those of the agenda, and collects every content ever written at each address.

| Group | Systems |
|---|---|
| determinate, with boundary streams where the system has them | `examples/factorization`, `examples/payment`, `examples/inheritance/witness`, `examples/passage/rhythm`, `experiments/e1-loop/while-do`, `experiments/e2-end/iteration`, `experiments/e4-demand/sparse`, `experiments/e4-demand/cycle` |
| new abstractions born from the events of others | `experiments/e6-decomposition/split-witness-full` |
| resolved by the context it finds (D1) | `examples/prime-witnesses` |
| judgments that read the latest state of other streams | `examples/passage/snapshot`, `examples/passage/direct` |
| the merge of `snapshot`, naming its reads | `systems/snapshot-named` (new) |

**Part C, changes of versions, every schedule.** The program follows every sequence of steps of two
new systems and collects every final set of events:

* `systems/change-foreign`: `authority_1` carries version 2 of the criterion of `a`, `authority_2`
  that of `b`; version 1 of `a` admits an act after an event of `authority_2`, version 1 of `b` after
  an event of `authority_1`, and version 2 of each admits nothing;
* `systems/change-own`: the same, but each authority only states the change, and `a` and `b` carry
  their own next version in an event of their own stream.

**Part D, one account, every schedule.** An account holds 1 and `p` and `q` each want to withdraw 1:

| System | Specification |
|---|---|
| `systems/withdrawal-latest` | each is admitted when the other is not in the record; the judgment reads the latest state |
| `systems/withdrawal-open` | the same rule, but each event names how many events of the other it has read |
| `systems/withdrawal-account` | (1) both state a request; `account` enters the requests one by one in its stream; a withdrawal is admitted when its request is among the first HOLDS = 1 entries |
| `systems/withdrawal-agreement` | (2) `claim_p` and `claim_q` record one entry each, a claim or a pass; `p` and `q` wait for both; the first HOLDS = 1 claims in the order p, q are admitted |
| `systems/withdrawal-compensation` | (3) the withdrawals of `withdrawal-open`, and `refund`, which admits a compensation of the withdrawal of `q` once both withdrawals are recorded |
| `systems/withdrawal-successor` | (1) and (3): `account_2` takes over from `account_1` at any time, while `account_1` may still write. Each enters at most HOLDS = 1 requests in its own stream; `account_2` names how many entries of `account_1` it has read and enters a request only if it has read none. A withdrawal is admitted when one of the accounts has entered its request. If both withdrawals are recorded, `refund` compensates the one that `account_1` has not entered |
| `systems/withdrawal-successor-stopped` | the same, and `account_1` never writes |

For every final set of Parts C and D the program tests all orders of its events by the replay of the
judgments and compares the result with the relation →, computed from its definition by judging each event on
every copy within the set. It also runs `withdrawal-account` with two workers for `account`, and
`withdrawal-agreement` with two workers for every lineage, with only `q` claiming, and with a `claim_q` that
never answers.

## 5. Predictions

* **P1 (Part A).** In every instance the Valid orders that keep reads before their readers are exactly
  the linear extensions of →; there is one if and only if → is acyclic. In the control at least one
  instance has an acyclic → and no Valid order.
* **P2 (Proposition 20; Parts B, C and D).** In every run every event replays on its reads.
* **P3 (Theorem W; the determinate systems and `split-witness-full`).** In every run every copy replays in
  full, all copies hold the same streams, these are the streams of the agenda, and no address is ever
  written with two contents, also with two workers and crashes. For at least one of these systems two
  copies of one run hold the same events in different orders.
* **P4 (Part B, the other systems).** `prime-witnesses`: every judgment replays on every copy, the
  copies of one run agree, and the stream of `goldbach` differs between runs. `snapshot` and
  `direct`: every judgment replays on the copy of the writer of `merge`, and of `passage` for
  `direct`; in some run a judgment fails on another copy. `snapshot-named`: every judgment replays on
  every copy.
* **P5 (Part C).** `change-foreign`: some final sets hold an act of `a` and an act of `b`, each under
  version 1 with the other's authority read; these and only these have no Valid order. `change-own`: every
  linear extension of the reads is Valid for every final set.
* **P6 (Part D, no specification for the account).** `withdrawal-open` and `withdrawal-latest`: six sequences
  of steps, four of which admit both withdrawals. In `withdrawal-open` every order of the events is Valid; in
  `withdrawal-latest` none is when both are admitted.
* **P7 (Part D, the three specifications).** Every linear extension of the reads is Valid in all of them.
  * `withdrawal-account`: in every sequence exactly one of `p` and `q` is admitted, the one that the first
    event of `account` names.
  * `withdrawal-agreement`: with both claiming, `p` alone in every sequence; with only `q` claiming, `q`
    alone; with a silent `claim_q`, nothing: the withdrawals stay Pending.
  * `withdrawal-compensation`: a compensation is recorded in exactly the sequences that admit both
    withdrawals, always for `q`, so every final set leaves one withdrawal that counts.
* **P8 (why W2 names a stream by its writer).** With two workers that write `account` under one name some
  sequence writes two contents at one address of `account`. With two workers for every lineage of
  `withdrawal-agreement` none does.
* **P9 (Lemma 12, Parts C and D).** For every final set a Valid order that keeps reads before their
  readers exists if and only if → is acyclic.
* **P10 (Corollary 13).** `withdrawal-successor`: in some sequences both withdrawals are admitted, one through each
  account; a compensation is recorded in exactly these, for the withdrawal that `account_1` has not entered, so every
  final set leaves one withdrawal that counts. No address receives two contents, and every linear extension of the
  reads is Valid. `withdrawal-successor-stopped`: exactly one withdrawal is admitted in every sequence, through
  `account_2`, and nothing is compensated.

The statements are proved in the paper. The study tests that the program satisfies their conditions, that each
condition is needed where the paper says so, and that the three specifications of the account behave as
described.

## 6. What the study does not show

It runs in one process, and a copy is lost or late only as the model above says. Corrupted messages,
false senders and a real distributed store are not modeled. The delay is a number of steps, not a
time.

## 7. Files

`copies.py` (the copies, the transfer and the schedules), `order.py` (Lemma 12), `run.py`, `systems/`,
`results/`.

## Changes

* **31 December 2026, before any run of Parts C and D: two levels.** The registered text treated two
  withdrawals from one account as a counterexample to a common order of the record. A resource is
  not a primitive of the calculus, and its rule belongs to the system. The statements are therefore divided:
  Proposition 20 says what the calculus gives on copies without any condition on a resource, once an
  event names its reads; Lemma 12 says when judgments of the latest state look like judgments over one
  store; and the account is specified in three ways, with compensation as the third. New systems:
  `withdrawal-open`, `withdrawal-agreement` and `withdrawal-compensation`; `withdrawal-absence` is now
  `withdrawal-latest` and `withdrawal-merge` is `withdrawal-account`. New predictions: P2, the second half of P6,
  and P7 for the agreement and the compensation; the others are the registered ones under new numbers.
* **31 December 2026, after a first trial of `copies.py`** (one seed per system, no result kept). The list
  of possible transfers is updated after each step instead of being computed again, and
  `split-witness-full`, which needs 80 copies, has 3 runs instead of 40, because one run takes minutes.
* **31 December 2026, in a trial with five seeds.** `examples/passage/direct` has no determinate lineage, so its 40
  runs all have one worker for every lineage and no crash.
* **31 December 2026, after the results of P1–P9 and before any code of the new systems: replacement without
  agreement.** Corollary 13 said that several workers which may write the next event of one lineage that is not
  determinate need a consensus. That case arises only if a second worker continues the stream of the first. A worker
  that writes a stream of its own needs no agreement, and a conflict between two streams is a matter of the system,
  corrected by a compensation. So (W2) names a stream by its writer, Corollary 13 has a new text, P8 keeps its content and
  shows why (W2) is stated so, and `withdrawal-successor`, `withdrawal-successor-stopped` and P10 are new. The results of
  P1–P9 do not change.
* **31 December 2026, after the run of the new systems: part (i) of Corollary 13 has the wording of the paper.** The first
  wording said that every admission is determined by its context. For a merge or a boundary event only the judgment
  is; its candidate is recorded. No prediction and no result depends on the wording.
* **31 December 2026, after the runs, clarification of the statements.** Section 2 above preserves the
  registered statements. For the current hypotheses use §5.7 of the paper and the
  [study report](README.md). The comparison of streams with the reference uses payloads.
  The separate conflict check includes versions and carried specifications. The search over
  orders tests local indices and judgments. Reproducing an admission under Proposition 20
  requires stability of the bound realization and preservation of the constructor as well.
  Corollary 13 compares compensations for fixed named inputs. In the replacement experiment
  both distinct withdrawals must be recorded to trigger a refund. No prediction, schedule,
  system specification or archived result has changed.
* **31 December 2026, after the runs: Corollary 15.** The paper now states apart what the runs with two workers for each
  determinate lineage show: all proposals at one address are the same record, so the workers need no agreement. P3 and
  P8 test it as registered. No prediction and no result changes.
