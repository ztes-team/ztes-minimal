# Execution on one record and on distributed copies

Choose `central` or `workers` in `ztes.yaml` to run the same system, specifications and plan.
Both modes use a **single ordered record**. The [study of delayed copies](#a-record-kept-only-in-copies)
uses separate stores to examine the additional hypotheses in §5.7 of the paper.

**Core calculus.** For a bound invocation and its ordered prefix, Axiom 0 specifies realization,
judgment and admission. At a finite observation, Pending (printed as `Not Yet`) supplies no completed
content and causes no append. It does not prove that realization will never finish. A completed
result goes to the criterion. A positive judgment allows the logical constructor to produce the
event. Distinct invocations can contribute equal content. The schedule remains a separate choice.

**Realization.** Z₀ implements the admission steps. The [substrate](substrate.md) supplies
storage and replay, while the agenda or workers decide when to attempt an invocation.
The system's specifications supply its domain rules. For example, a rule about which withdrawal
to compensate belongs to the account system.

## The two modes

```yaml
execution:
  mode: central     # one agenda and one instance of Z₀ invoke the abstractions in turn
```

```yaml
execution:
  mode: workers     # one worker per abstraction, each with its own instance of Z₀
  local: true       # the workers are threads of this process (false: they run elsewhere)
```

For a single run use `python -m ztes run examples/factorization --workers`.

| | `central` | `workers` |
|---|---|---|
| who invokes an abstraction | the agenda (`system/agenda.py`) | the abstraction's own worker (`system/workers.py`) |
| instances of Z₀ | one | one per abstraction, and one for the plan |
| who appends to C | that one instance | every worker, by the same conditional insert at position n |
| where ω and τ are evaluated | in process, or in services called by Z₀ (`services`) | inside each worker |
| order of invocations | fixed by the agenda | decided by a race |
| an interrupted run | continued from the record | started again |

Both modes work on every store. With `store.backend: redis` and `execution.local: false` each
worker is a process or container of its own, writing to the same database. The following commands start workers and the plan.

```bash
python -m ztes work examples/factorization targets --config ztes.yaml &
python -m ztes work examples/factorization primes  --config ztes.yaml &
python -m ztes work examples/factorization factor  --config ztes.yaml &
python -m ztes run  examples/factorization         --config ztes.yaml     # the plan; then tells them to stop
```

## Scheduling, reuse and replay on a single record

A worker evaluates on the prefix it has read. After resolving the active bindings, an invocation
selects its inputs from the event horizon of the declared lineages (§5.1). This separation has
three consequences for the implementation.

1. **When to try again.** After `Not Yet` or `false`, the worker waits for an event in its
   horizon or own lineage, or for a change to its specifications. This scheduling rule relies on
   the evaluation and source conventions of these systems.
2. **When to reuse a result.** Suppose another worker takes position n. For a fixed bound invocation
   and fixed versions, equal selected inputs preserve definedness, content when defined, and the
   judgment under the factorization hypothesis of Lemma 6. A retry retains the invocation key.
   [Z0._stands](../ztes/substrate/z0.py) checks intervening events for the worker's own lineage,
   its declared horizon and changes to its specifications, including carried changes. If the check
   succeeds and the proposal carries no specifications, the worker may retry the append without
   recomputing the content. It constructs the event for the new position and predecessor.
3. **When to stop.** The coordinator checks that every worker reports no further admission at the
   same length n and that the record still has length n. It adopts abstractions introduced by
   carried specifications from the very prefix used to check the reports. This establishes
   `Terminal_r(C)` for the regime and invocation set used here. Silence alone cannot do so.

Three comparisons serve different purposes.

* **One history.** Judgment replay checks recorded content on its original prefix under the versions
  then in force (R2). [Full replay](../ztes/substrate/replay.py) also recomputes internal content.
  An admissible recorded value need not be the value the realization produces.
* **Two histories.** Theorem K compares the named contents and applicable versions of a determinate
  subsystem under fair execution, stable maps, the same initial configuration and fixed external
  inputs, including external merges and boundary streams. For finitely many governing changes,
  K2 also fixes their ordered lists at the corresponding local counts. An update at local count
  k affects subsequent admissions. Updates at the same count act in their recorded order.
* **A particular system.** The worker tests compare final abstraction states and the fields
  of `expect` with the agenda run. Schedule-dependent answers can satisfy all those checks.
  The following examples show which quantities changed in the reported schedules.

| Example | What depends on the schedule | What does not |
|---|---|---|
| `prime-witnesses` | which primes `goldbach` admits for an even number (10 = 3 + 7 or 5 + 5): it resolves each even number against the primes recorded when it is invoked | the even numbers answered, the primes, the twins |
| `aco-draw` | how many improvements `best` records (3 to 5): it sees the tours recorded when it is invoked | every draw, every tour, the best length 54 |
| `tsp-bnb` | how many nodes the search expands before a bound is recorded (the record had 70 to 73 events in 40 runs) | the optimal tour, its length 38, the proof of optimality |
| every example | the counts of the profile (invocations, Not Yet, false): they count the schedule | the admitted events they are checked against |

In `prime-witnesses`, the first specification uses the evidence available at invocation. A second
specification in the same directory waits for the relevant input horizon to be complete. The test
`test_waiting_for_the_complete_horizon_makes_the_answer_independent_of_the_schedule` compares the
resulting answers. A general claim of agreement still requires the hypotheses of Theorem K.
A system can state schedule-independent requirements in `"expect": {"any_schedule": …}` in
`system.json`. Without that part, the checks use the full `expect` declaration.

## Restarting a worker on the shared record

The worker recovers the prefix and applicable versions. Its first invocation after restart
uses the prefix it finds. An event appended just before a failure remains in the record.
For a declared local source [the worker](../ztes/system/workers.py) skips one draw per
recorded admission of its own lineage. This recovers the cursor if the source is reproducible
and each consumed draw corresponds to one such admission in order. A refused draw can
advance the source without an admission. In that case the admission count alone cannot
recover progress. Exact resumption needs additional evidence, such as a durable source
offset tied to the record. Unrecorded attempts may also be absent from the profile.

The restart tests injected failures before an invocation or immediately after an append.
In the longer series of 180 runs with 6,270 interruptions, the source records replayed and
`expect` held. The coordinator waits for the worker's report subject to `execution.timeout`.
An interruption can change the order of admissions and therefore the inputs visible to a later
invocation. Whether the output stream remains unchanged depends on the hypotheses above.

## What stays in one place

* **The order of C.** All workers append to one store with one conditional insert, so one place
  decides the order (S1.1). With Redis this is the primary.
* **The plan.** A coordinator pauses the workers while recording specifications (phases 1
  and 2), governed changes and the KPI. Workers resume after the planned transition.
* **Termination.** The coordinator compares what the workers report.

Workers and coordinator exchange **notes** in the store (`control`, `worker|<name>`).
These mutable coordination values do not enter the event sequence. Judgment and replay ignore them.

## What was tested

[Worker tests](../tests/test_workers.py) discover the current examples from their system files.
The longer runs below refer to the reported example sets at the time of measurement.

| Configuration | Result |
|---|---|
| ten examples, workers as threads, on memory, diskcache and Redis (fakeredis, batch 5) | R2 holds, states as under the agenda, `expect` holds |
| ten examples, each under 40 schedules made by random pauses (400 runs) | Replay passed throughout. The order differed from the agenda in 296 runs, including all 40 for `agent` and none for `sqrt2` and `tsp`. The per-lineage histories of `agent` matched the agenda in all 40 runs. |
| `factorization` with three worker processes and a coordinator process on one diskcache record | the 27 events of the agenda, R2 holds, the workers stop when told |
| a race lost to an event outside the horizon | appended one position later, the ontology evaluated once |
| a race lost to an event inside the horizon | judged again, the ontology evaluated twice |
| workers interrupted at random and restarted (4 runs each in the tests, 20 in the longer run) | R2, final states, `expect` and the draws in `aco-draw` agree with the uninterrupted runs. |
| a worker that starts late | The coordinator waits for it and the usual record results. |
| absent workers or a failing specification | The coordinator reports why it stopped. The record stays valid. |
| the same systems in `central` mode on every store and service option (`tests/test_config.py`) | the same record, event for event |

The tests used simulated Redis and local processes. They did not cover a replicated Redis deployment,
multiple machines or process termination by the operating system.

## A record kept only in copies

The [X32 driver](../experiments/delay/run.py) simulates delayed delivery in a single process.
Workers use local Z₀ stores, and their receipt orders can differ. This setup is an experiment
outside the two configuration modes. Nobody decides one order of the whole record.

### What the store, the specification and the system provide

* **The store.** An address (lineage, position in the lineage) keeps one record. The events of one stream arrive in
  their order, and every event that a worker needs arrives sooner or later. No conditional insert between two
  abstractions and no consensus protocol is needed.
* **The specification.** An ontology that waits for its complete horizon needs nothing more. Its lineage is the same
  under every delay, and two workers write the same record at the same address (Corollary 15). An abstraction that reads
  the latest state names what it has read, in its ontology as well as in its criterion, and writes a stream of its own. An
  abstraction adopts a change of its rules in an event of its own.
* **The system.** A resource, such as an account, is not a primitive of the calculus. It is an abstraction, and its state
  is a function of its stream. Whether two correct admissions together break a rule of the system, and whether the system waits,
  agrees by a rule or compensates, is written in specifications
  ([three of them](../experiments/delay/README.md#the-rule-of-a-system-one-account-three-specifications)).
* **Replacing a worker.** A worker that takes over writes a second stream and reads the first (Corollary 13). Nobody has to
  establish whether the first worker has stopped. If both have acted and the system does not accept that, a
  [compensation](../experiments/delay/systems/withdrawal-successor/DESIGN.md) corrects it, and the record keeps all the events.
* **State and its synchronization.** The basic model has no state that a protocol would synchronize. A state is a function
  of the recorded context, and an admitted event is never overwritten. Paxos and Raft synchronize the replicas of a state and may
  replace tentative data before a decision. A system can specify them, with an event for each step. It needs that only if it
  demands one irrevocable choice for an effect outside the record that cannot be compensated.

### Local tests and retained writes

In Definition 15 a copy U gives one prefix per stream. A particular proposal uses the worker's
actual ordered receipt sequence S extending the common base C* and inducing U. The order within
each stream is fixed. The relative order of two streams may vary. A local test requires its
bindings, selected inputs and evidence to be available. S itself may have gaps in the dependencies
of other entries. Local success produces a proposal.

Under W1 each occupied address keeps one complete record. Only first writes enter D. The logical
address (α, k) names the k-th occurrence of the persistent lineage α across version changes.
Storage positions and predecessor links may depend on the local order.

**Writing without agreement (Corollary 15).** For a determinate lineage W1 needs no choice between the workers.
The address is the key of the invocation, and the record holds the address, the content and the applicable versions. All
successful proposals at one address are then the same record, so a plain write suffices and a repeated write changes nothing.
Read lengths travel with the record as evidence. If they, or a free invocation key, were part of the record, two equal
contents could give two records, and the store would have to keep one of them with its evidence. X32 has the first form: its
workers never test whether an address is taken by another copy.

**Proposition 20.** For a finite set of retained events closed under reads, one can construct a
single execution after C* in any order that respects those reads, subject to the following conditions.

* Every read is supplied by the base or an earlier first write. W3 fixes each initial binding and
  restricts subsequent changes to its own lineage. At position k, every allowed prefix P contains
  exactly k − 1 earlier entries of that lineage.
* The original invocation still realizes the recorded content and passes its criterion on P.
  This follows from stability of that invocation or exact named selection with Lemma 6. A named
  read binds the cut **before** evaluation. A cross-stream order used by a realization must be
  forced by dependencies or supplied as a previously recorded input. For example, both `abm` and
  `bam` put the inputs before m. A merge m that recomputes which came first can give different
  results on those prefixes.
* The logical constructor reproduces every field of the retained event, including its invocation
  and evidence. If a global position, predecessor or full active vector belongs to the logical
  event, the dependencies must preserve it too. R2 on the reconstructed execution requires
  effective resolution of the full active version vector.

### Agreement across workers and histories

**Theorem W(a).** Fix an address within one D. Every locally successful proposal on a determinate
lineage, even one that loses the write, must follow the same partial map for its local prefix and
applicable versions. The compatible input tuples must include the componentwise maximum of any two
compatible witnesses, whether or not any worker saw that maximum. Input stability preserves both
values there. Single-valuedness gives equal named contents. Keys and read lengths can still differ.
W2 allows at most one successful proposal per address on other lineages.

**Theorem W(b–c).** W4 requires delivery and retention of finite input witnesses and eventual
admission at a persistently enabled vacant address. Under these progress assumptions and
Theorem K's closure, finiteness and comparison conditions, enumerating retained first writes gives
a fair execution. Apply K to compare the named contents and applicable versions of determinate
streams. A lineage registered after C* is inactive until its common initial registration at local
count zero. A delay that changes an external merge observation changes the comparison inputs.

### What the experiments check

* The [copy experiment](../experiments/delay/copies.py) compares payload streams excluding
  `profile` with one another and with the agenda. A separate check for conflicting writes compares
  payload, applicable versions and carried specifications at an address, excluding read lengths.
  In 323 runs of the determinate systems, these checks and full replay passed, even though copies
  differed in order in 239 runs.
* Across 483 runs, the version and criterion checks on recorded reads passed for 41,934 entries,
  one representative per address from the first final copy in each run. In all 40 `snapshot` runs
  at least one receiving copy failed judgment replay. For
  [`snapshot-named`](../experiments/delay/systems/snapshot-named/DESIGN.md) all judgments replayed,
  but full replay failed on at least one receiving copy in each of the 40 runs. Its criterion uses
  the recorded lengths, while its realization counts the entries currently present. This control
  illustrates why Proposition 20 requires the realization itself to preserve the bound selection.
* In [Lemma 12](../experiments/delay/order.py) an earlier objection can defeat applicability of a
  recorded version even when the current criterion accepts the content. In a Valid order the
  constructor equality and S1.2 give applicable references, and S1.5 gives acceptance. The converse
  requires the joint hypothesis for all eligible prefixes without an objection, including
  constructor equality. The search checks local indices, versions and criteria on 75 conflict-free
  final sets. It does not independently reconstruct every logical event. A separate enumeration
  uses 46,656 four-event instances with individual objections supplied in advance.
* [X33](../experiments/separate-logs/README.md) asks a narrower question about one historical
  judgment (Corollary 12). Given complete authentic streams, streamwise selectors, latest binding
  declarations and the necessary named cuts and merge evidence, the adjacent entries certify a
  proposed cut using at most two comparisons with the target, excluding the target itself.
  The driver derives cuts from the original order, checks the recovered criterion address against
  the recorded address and evaluates the content with the recovered criterion in three joins.
  The 6,652 comparisons over 5,441 log occurrences in scope count certificate entries.
  Finding the cuts incurs a separate cost.

### Account policies as a domain example

An account is an abstraction. Its specifications determine whether two admitted withdrawals violate
a resource constraint. X32 compares [three policies](../experiments/delay/README.md) on the same
Z₀. A replacement writer on a fresh lineage can coexist with its predecessor because their addresses
are disjoint. In [the replacement system](../experiments/delay/systems/withdrawal-successor/DESIGN.md)
both accounts can select the same request, leaving a single withdrawal. Compensation occurs exactly
when **both distinct withdrawals** p and q are recorded. It reverses the withdrawal that
`account_1` did not select.

For the stream-agreement conclusion of Corollary 13(iii), both the conflict test and the
compensation content must depend only on the fixed addresses, named contents, applicable versions
and other inputs fixed across the compared runs. A rule that reads a variable invocation key
can distinguish histories whose named streams agree. The section uses no consensus
protocol and gives none.

## Limits of the shared-store modes

* **Appends have one order.** Workers evaluate ontologies and criteria in parallel but contend
  for each position in C. The measurements in `experiments/time_modes.py` used 30 runs per
  mode with threads in one process. On a two-core machine (CPython 3.13, Linux) the medians
  were 3 to 5 ms for `central` against 11 to 19 ms for `workers` on the five small examples, where
  the workers mostly wait for each other, and 36 to 64 ms against 72 to 99 ms on the five larger
  ones.
* **Workers poll.** An idle worker looks at the record every `execution.poll` seconds.
* **One primary.** The Redis configuration delegates ordering to the primary. Durability across
  node failures requires a separate argument about the storage backend.
* **One worker per abstraction.** A conditional insert protects each position. Multiple workers
  serving one boundary source would also need to coordinate the consumption of occurrences.
  The operator or test harness restarts an interrupted worker. A failing specification ends
  the run. Coordinator failure requires a fresh run because only the agenda implements
  continuation of a plan from its record (`system/resume.py`).
* **A plan that pauses after k admissions** (`"max_admissions"`) is honoured exactly, but which k
  events they are is the schedule's choice.
* **`--trace`** follows the agenda and is not available with workers.
