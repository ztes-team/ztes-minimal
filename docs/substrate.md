# How the substrate works

*How Z₀, the record and the tooling of ZTES Minimal realize the execution model: components,
phase 3, carried specifications, atomic append, failures, the agenda and termination, deployment,
configuration, local and distributed execution, execution indicators, performance and the Python
API; then the eight conditions of the architecture S1, each broken by a defective mechanism. Back to
the [README](../README.md).*


## Components: the model and the substrate

The package keeps the **model**, what a specification is and how it is evaluated, apart from the
**substrate** Z₀ that records and executes it. Dependencies go one way: `system` → `substrate` →
`model`. The model does not import the substrate (a test checks this) and never writes C; the
substrate contains no domain content.

Every module starts with a header naming the parts of the paper it implements, and docstrings and
comments use one set of tags:

| Tag | Part of the model | |
|---|---|---|
| `[C]` | epistemic axis: the record, what is read from it (κ(C)), how it is written | |
| `[ω]` | ontological axis: Sω, realization, ⊥ (Not Yet) | D1 |
| `[τ]` | eschatological axis: Sτ, judgment, exactly one Boolean | D2 |
| `[Z₀]` | Z₀, the fixed admission procedure of the zero-tier execution substrate (S1 together with Z₀): Axiom 0, τ_root, the only writer to C | §3.4.1 |
| `[A0]` | one application of Axiom 0: an invocation, steps 3a, 3b, 3c | |
| `[S1.k]`, `[R1]`, `[R2]` | the substrate conditions and what they guarantee | §3.3, §4.2 |

The same tags mark the specifications of the examples (`"note"` fields, comments in function
bodies), so that every part of a system says which axis it belongs to.

| Package | Module | Role | Paper |
|---|---|---|---|
| **model**: the OEE model | `epistemic.py` [C] | κ(C): bindings over C, maps, constants, derived values; the horizon a specification declares | §9.1.1, S1.4, Def. 10 |
| | `ontological.py` [ω] | Sω: realization, ω or ⊥ | §3.4.1, D1 |
| | `eschatological.py` [τ] | Sτ: judgment, exactly one Boolean | §3.4.1, D2 |
| | `view.py` [C] | the record as the model reads it: a prefix Cⁿ as a view, and its index | S1.1, §9.1 |
| | `language.py` | the language of bodies: expressions, functions, libraries (`lib.py`); determinism | §3.4.4, S1.2 |
| | `types.py` [C] | codecs between JSON payloads and computed values | §3.2.5 |
| | `validation.py` | well-formedness of a specification as an API, with located reasons | §3.4.4 |
| | `explain.py` | the same evaluation step by step (`--trace`, `explain`) | – |
| | `errors.py` | ⊥ (`Undefined`) and defects of specifications (`SpecError`) | §3.4.1 |
| **substrate**: Z₀ and C | `store.py` [C] | the medium of C: append-only; the only write is one atomic conditional insert | S1.1, §9.1 |
| | `events.py` [C] | events ⟨coordinate, payload⟩ and Rec; hash link to the previous event | §3.2.5, S1.2, S1.4, S1.5 |
| | `lookups.py` [C] | admitted and active versions, event horizons | S1.3, Definition 10 |
| | `governance.py` [Z₀] | τ_root: the API (model.validation) and the lineage in C; gives the reason of a refusal; the specifications a candidate carries | §3.4.1, §4.2.7, R1 |
| | `z0.py` [Z₀] | **Z₀**: Axiom 0; phases 1, 2, 3; the only writer to C | §3.4.1, §3.4.3 |
| | `replay.py` [R2] | R2 replay; each check is named by the S1 condition it protects | §4.2.6, Theorem C′ |
| | `service.py` [ω][τ] | one stateless microservice per abstraction: Z₀ asks it for steps 3a and 3b | §3.4.4, §9.1.1 |
| **system**: tooling | `authoring.py` | step 0: short specification files and shared declarations, expanded into complete specifications | – |
| | `system.py` | load a system, run its plan, start its services | – |
| | `agenda.py` [Z₀] | phase 3: the agenda, termination, the final state of each abstraction | §4.6.5, §6.3 |
| | `checks.py` | the static check of a system, with the same rules as τ_root | – |
| | `kpi.py` | execution indicators as abstractions above Z₀: `profile` (boundary) and the system's `kpi` | §5.2, §6.4 |
| | `report.py` | the record as text, `explain`, `expect`, the R2 report | – |
| | `scaffold.py` | `new`: a valid starting system with DESIGN.md | – |
| | `__main__.py` | `new`, `check`, `design`, `run`, `verify`, `explain`, `serve` | – |

(`service.py` sits at the top of the package, as the boundary between Z₀ and the model.)

## Phase 3: one invocation of Axiom 0

```
3a  ω := Sω(Cⁿ)                    ⊥ → Not Yet: τ is not called, nothing is appended   (D1)
3b  b := Sτ(Cⁿ, ω)                 false → nothing is appended                        (D2)
3c  put_if_absent(n, Rec(Cⁿ, ω))   only if b is true
```

Phases 1 and 2 only record specifications. Evaluation happens only in phase 3. Not Yet is not a
value of either function: it is the decision of Z₀ not to append when ω is undefined in Cⁿ.

## Specifications carried by a candidate

A specification enters C in one of two ways, both judged by τ_root: the plan records it from a file
(phases 1 and 2, the step `govern`), or a candidate carries it in phase 3. An ontology whose record
type has one field of type `{"list": "specification"}` carries, in that field, the specifications
it proposes. In one invocation:

```
3a  ω := Sω(Cⁿ); every ontology ω carries is bound to the criterion active at its place (as in phase 2)
3b  b := Sτ(Cⁿ, ω)                 the criterion of the proposer judges the whole candidate
    τ_root, in order               each carried specification on Cⁿ and the ones before it; one refused → false
3c  put_if_absent(n, Rec(Cⁿ, ω))   one execution event; its coordinate lists what it carries
```

Every carried specification is an admitted version from that event on (S1.3), and replay checks
it as a specification event. A carried specification is code executed in the process: τ_root
checks the rules of the language, which are rules of discipline and not a security sandbox, so a
proposer builds carried specifications only from trusted sources, never from the answer of an
external service. Z₀ knows no kinds of abstraction: who may change what is a question
for the criterion of the proposer, which may read a policy recorded in C. An abstraction whose
specifications are carried goes back on the agenda, and one the system did not have is adopted
(`System.adopt`), by workers with a worker of its own. Whether a change takes effect at the same
position under every schedule is a property of the system: the proposer decides at every point
where a decision is due, and the abstractions it may change wait for that decision. The design is
in [`docs/specifications-in-execution.md`](specifications-in-execution.md); how to write such
a system, in [`docs/writing-a-system.md`](writing-a-system.md).

## Atomic append

The key of an event is its position n. Z₀ takes Cⁿ, obtains ω and the judgment on that
prefix, and writes with `put_if_absent(n, event)`: diskcache `add` under the key `C|n`, or Redis
`SET {record}|n … NX`. If
another instance of Z₀ has already written position n, the insert fails. If the event that took the
position is outside the event horizon of the abstraction, the candidate and its judgment are the same
on Cⁿ⁺¹ (Lemma 6) and the insert is repeated there; otherwise the invocation is judged again
on Cⁿ⁺¹. Z₀ does not read back what it has appended: an admitted event costs one request to the
store. An invocation that appends nothing (Not Yet, false) is reported only after one request has
confirmed that position n is still free, that is, that Cⁿ was the latest prefix. The event at position n is therefore always one whose candidate and judgment hold on exactly Cⁿ. A pre-incremented
counter would not give this guarantee, because it reserves a position before the judgment. Each
event also carries the hash of its predecessor, so the record certifies itself (S1.5).

## What the substrate does when something goes wrong

| Situation | Behaviour |
|---|---|
| the process stops after any event | the append is atomic, so C is a valid prefix. Running the same plan on the same record continues it: the schedule is walked again against the record (`system/resume.py`), nothing is rewritten, and the result is the record an uninterrupted run would give, the KPI profile included |
| the store holds a record of another system | the first event that differs is reported (`DifferentRecord`); nothing is appended |
| a stored event was changed | every event is checked against the hash of its predecessor when it is first read; execution stops (`CorruptRecord`). `verify` reads without that check, because its task is to say where and why the record fails |
| an abstraction service does not answer | steps 3a and 3b write nothing, so the call is repeated (`services.retries`, each within `services.timeout`); then the invocation ends with `ServiceUnavailable` and nothing is appended |
| a service reads a replica that does not hold Cⁿ yet | the service waits (`read.wait`) and never answers on a shorter prefix; replica lag costs time and cannot change a judgment. If the replica stays behind: `ServiceUnavailable`, nothing appended |
| Redis does not give the durability asked for | the store does not open (`NotDurable`) |
| an append is not confirmed by the required replicas | the run stops (`NotDurable`); the event is on the primary, and the same command continues from the record |
| a specification fails while it is evaluated | `SpecError` with the location of the expression; the run stops, the record stays valid |
| two instances of Z₀ judge on the same prefix | one conditional insert succeeds; the other appends one position later if its horizon is untouched, and judges again if not |

Addresses of specifications and the links between events are full SHA-256 hashes; the listing of a
record shows their first sixteen characters.

## The agenda and termination

Phase 3 is driven by an agenda, as in a three-phase simulation:

1. At the start every abstraction is on the agenda.
2. Z₀ takes one abstraction and applies Axiom 0.
   * **admitted:** the abstraction and every abstraction whose horizon contains it go back on the
     agenda;
   * **Not Yet or false:** the abstraction leaves the agenda and waits. Not Yet has two grounds:
     the horizon is incomplete (a required event is not in Cⁿ; the body is not evaluated), or the
     body, computed on a complete horizon, yields no candidate. false means that a candidate exists and τ refuses it on this prefix. Its result depends only on
     the events in its horizon and on its active specifications, so it can change only when one of
     those lineages gains an event or when a governed change gives it a new specification.
3. **The agenda is empty.** No abstraction generates events, and no abstraction waits for an event
   that can still occur in its horizon: Terminal_r(C) holds. Because every body is a terminating
   expression over declared inputs, this is established exactly, not estimated by waiting.

A governed change starts a new regime (§4.6.5): the changed abstraction goes back on the agenda and
execution continues. Lineages outside the system (external abstractions) deliver no events yet, so
their readers stay in permanent wait. A criterion that never closes would run forever; the
substrate stops at an admission limit and reports that the system is not terminal.

## Deployment as separate microservices

`run --http` starts the services as threads of one process, for demonstration. In a deployment each
abstraction runs as its own process, reading the shared record, and Z₀ calls them by URL:

```bash
python -m ztes serve examples/sqrt2 lower --port 8701 --redis redis://host:6379/0
python -m ztes serve examples/sqrt2 upper --port 8702 --redis redis://host:6379/0
echo '{"lower": "http://host:8701", "upper": "http://host:8702"}' > services.json
python -m ztes run   examples/sqrt2 --redis redis://host:6379/0 --services services.json
```

The services never write to C; only Z₀ does, through the atomic conditional insert. A
specification that fails inside a service is reported to Z₀ with its location, as in-process.
`--record DIR` instead of `--redis` shares a local record between processes on one machine.
The same deployment is written once in `ztes.yaml` (next section): each service then reads the
replica nearest to it, and only Z₀ talks to the primary.

## Configuration: `ztes.yaml`

`system.json` says what is executed; `ztes.yaml` says on what. The file in this repository states
the defaults, and every option is in it:

```yaml
store:
  backend: redis                      # memory | disk | redis
  url: ${ZTES_PRIMARY}                # the primary, the only place Z₀ appends
  record: sqrt2                       # several records may share one database
  durability: always                  # always | everysec | none: checked when the store opens
  replicas: 1                         # replicas that must confirm every append (WAIT)
  batch: 256                          # events fetched by one read (MGET)
read:
  url: ${ZTES_REPLICA}                # the replica next to this service
  wait: 5.0                           # seconds a service waits until the replica holds Cⁿ
services:
  timeout: 10.0
  retries: 2
  urls: {lower: "http://lower:8701", upper: "http://upper:8702"}
```

`./ztes.yaml` is read if present, `--config FILE` names another, a value `${NAME}` comes from the
environment, and `--record`, `--redis`, `--http`, `--services` override the file. An unknown option
is an error, not a silent default.

**The configuration cannot change the record.** The same system gives the same events in memory,
on disk, on Redis with any batch size, with services in process, over HTTP, or reading a replica
(`tests/test_config.py` runs every example under these). What can change the record
(`admission_limit`, the seed of a source) is therefore in `system.json`, not here.

One option changes the order of events and nothing else: `execution.mode`.

## Local or distributed execution

```yaml
execution:
  mode: workers     # one worker per abstraction, each with its own instance of Z₀ (default: central)
```

or `python -m ztes run examples/factorization --workers`. In `central` mode one agenda and one
instance of Z₀ invoke the abstractions in turn. In `workers` mode every abstraction is a worker
that reads the record, applies Axiom 0 and appends to the one shared record itself; with Redis
and `execution.local: false` each worker is a process or container of its own
(`python -m ztes work SYSTEM ABSTRACTION`). The system is not touched: the same specifications
and the same plan are executed.

The order of invocations is then decided by a race, which Axiom 0 allows. Every record so
obtained replays under R2 and every abstraction ends in the same state. A result determined by
its inputs has the same history as under the agenda; a result resolved against the context it
finds (D1) may take another valid course. All ten examples were run under 400 random schedules
without a replay failure. A worker that fails is started again and continues from the record:
it holds no state of its own, so a failure is a delay (for the nine examples of 0.1.0, 180 runs
with 6,270 injected failures).

This is a demonstration that the execution can be distributed as an option of the configuration.
It is one possible distribution, kept small, and not the widest or the fastest one.
[`docs/distribution.md`](distribution.md) explains what stays in one place, what was
tested, and the limits.

Three properties make the distributed form simple. There is one writer path: Z₀ appends to the
primary with a conditional insert, so the order of C is decided in one place (S1.1). Everything
else only reads prefixes Cⁿ, which never change, so any replica can serve any service, and each
store object keeps what it has read; that is the whole cache, and it is never invalidated. And a
service names the prefix it needs by its length n: a replica that is behind makes it wait, so
replica lag affects speed and never a judgment. Not Yet is a different thing: it is a fact of Cⁿ
(ω is undefined there), and it is the same on every replica that holds Cⁿ.

## Execution indicators (KPI): abstractions above the substrate

KPI are not part of the calculus; they belong to the design of an execution. They are ordinary
abstractions, admitted by Z₀ under Axiom 0, that are invoked only when an indicator is needed: a plan
step `{"kpi": true}` (every example has one, at the end), or `System.measure(z0)` at any moment.
Admitted events are immutable, so nothing has to be computed before it is asked for. No primitive is added
(`system/kpi.py`):

* **`profile`**, generated for every system, is a boundary abstraction (§5.2: `"boundary": true`).
  Its candidate is the count of outcomes the agenda has observed for each abstraction: I
  invocations, A admitted, U ⊥ (Not Yet), F τ false, and H, the part of U
  decided by the horizon alone: a required event was not in Cⁿ and nothing was computed. U − H and
  F are then the invocations that computed without producing an event. U and F leave no event in
  C, so this is how they enter it. The criterion checks what C confirms (A equals the events of
  that abstraction, I = A + U + F, 0 ≤ H ≤ U, counts never decrease); the payload is retained as evidence and R2 re-judges it.
* **`kpi`**, optional and specific to a problem (`"kpi": "kpi"` in `system.json`), is an ordinary
  abstraction: its bindings read the latest profile and any domain lineage, so it can compute any
  indicator of that execution. An abstraction that reads its lineage (a heuristic agent) sees the
  indicators and is evaluated again after they are admitted; a new indicator is a governed change.

Counting outcomes is the agenda's bookkeeping, one counter per invocation; Z₀ and the model are
unchanged. `run --metrics [FILE]` adds a KPI step at the end if the plan has none and prints the
latest indicators (FILE: also as JSON). For `examples/tsp`:

```
   abstraction         I      A      U      H     F      α  state
   dp                450    448      2      0     0   1.00  wait
   tour              230      3    227    224     0   0.01  wait
   kpi: {"profile": 1, "questions": 3, "subproblems": 448, "needed": 720, "saved": 272, "tour_invocations": 230, "tour_not_yet": 227}
```

`saved` is what the record spared three independent Held–Karp runs; `tour` is woken after every
subproblem and is ⊥ 227 times, a property of its horizon visible only in the indicators; 224 of
them cost nothing, because its ontology declares the subproblems it requires (`"requires"`) and
the body is not evaluated before they exist. Cost: one
counter per invocation (not measurable in the TSP timings), and a KPI step of 0.2–0.3 ms (3 ms the
first time, when the KPI specifications are recorded); the record grows by two events per step.

## Performance

A single writer makes about 1.2 to 1.5 requests to the store per event: one append per admitted
event and one confirmation per invocation that appends nothing. Reads from Redis come in batches.
Each store object reads every event once: C is append-only, so events already read are kept with an
index (by lineage, by specification address, by version) and only new events are fetched. A prefix
Cⁿ is a view of the first n events, not a copy, and a service evaluating on the prefix that Z₀ has
just read does not touch the store at all. A binding decodes only what it needs (`count` and
`exists` decode nothing, `last` decodes one value). A `map` binding is kept in the index and
extended with each new event, so a body that looks up recorded values by key does not rebuild a
table from the whole lineage. What a specification needs independently of C (its namespace,
constants and derived values) is prepared once; expressions, function bodies and libraries are
compiled once; event horizons are computed once per pair of active versions.

Measured on this machine: 20,000 events of two interacting abstractions run in 0.8 s in memory and
3.4 s with diskcache, and replay in 0.4 s. The exact TSP of `examples/tsp`, run for a single
instance:

| Cities | Subproblems | Run | Per subproblem | Replay (R2) |
|---|---|---|---|---|
| 8 | 448 | 0.05 s | 0.1 ms | 0.02 s |
| 10 | 2,304 | 0.22 s | 0.1 ms | 0.08 s |
| 11 | 5,120 | 0.46 s | 0.1 ms | 0.18 s |

The cost of one invocation does not grow with the record: the ontology of `dp` reads the next
subproblem from the record (`ORDER[done]`) instead of searching for it, and every lookup goes
through the index. A phase-3 step stops at `admission_limit` (default 10,000; settable in
`system.json`), a guard against criteria that never close.

## Python API

A system can also be built in code and stored in the standard form:

```python
from ztes.substrate.replay import verify
from ztes.substrate.store import DiskStore, read
from ztes.system.system import System

system = System.from_dict({
    "system": "squares", "abstractions": ["sq"], "constants": {"N": 5},
    "bindings": {"k": {"from": "$self", "select": "count"}},
    "specifications": {
        "sq/criterion.v1": {"inputs": {"context": ["k"], "candidate": {"name": "w", "type": "integer"}},
                            "body": {"result": "k < N and w == k * k"}},
        "sq/ontology.v1":  {"inputs": {"context": ["k"]}, "returns": "integer",
                            "body": "def omega(k):\n    return k * k\n"},
    },
})
store = DiskStore("record")
system.run(store)
assert verify(read(store)) == []
system.save("examples/squares", design="# squares …")     # the same system as a directory
```


## The eight conditions, broken one at a time

`python -m ztes defects` runs the ant colony of `examples/aco` on a sound mechanism and then on
eight defective ones (`ztes/defects.py`), one for each essential condition of S1 (Theorem C,
Table 5; the deviations of Theorem D). Each defect is something an ordinary implementation of the
method would do, and each is found by the ordinary replay, which reads only the record:

| | Condition | The deviation | Replay stops with | Lost |
|---|---|---|---|---|
| 1 | append-only (S1.1) | evaporation overwrites a stored tour | the realization no longer matches the record | R2 |
| 2 | shared order (S1.1) | a writer that has not seen a governing event admits a tour | criterion version not active | R1 |
| 3 | recorded inputs (S1.2) | the random generator is kept outside the record | the realization is ⊥, the record has a tour | S1.2 |
| 4 | immutable versions (S1.3) | BETA is changed inside a recorded specification | specification address | R2 |
| 5 | endogenous activation (S1.3) | an operator switches the window, no event | ontology version not active | R1 |
| 6 | retained evidence (S1.4) | only the length of a tour is stored | the realization no longer matches the record | R2 |
| 7 | certification (S1.5) | a tour is appended after the budget is spent | criterion is false on replay | R2 |
| 8 | record, then activate | a new criterion judges before its event is recorded | criterion version not active | R1 |

The defects are built outside Z₀: each is a record Z₀ would not have written. The last column is
read from the check that failed (`replay.lost`), not asserted by the defect. In cases 1 and 6 the
verifier stops because it re-derives every candidate, which is more than R2 requires; the hash
link (case 1) and the re-judgment of the stored candidate (case 6) would stop it as well. In case 3
every stored tour still passes its criterion, so every judgment replays and R2 holds; what fails is
single-valuedness of the realization (S1.2), which only the full replay finds, because it
re-derives each candidate (§8.8).

