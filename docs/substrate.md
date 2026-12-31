# How the substrate works

[The calculus guide](calculus.md) states the core admission rule and the conditions used in
the paper. This page explains how ZTES Minimal implements that rule on one ordered record.
The three phases, service calls, conditional inserts and command-line labels describe this
implementation. An application supplies the domain objects and its ontology and criterion.
The [README](../README.md) gives the commands.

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
| `[ω]` | ontological axis, realization of content or a Pending observation (`Not Yet`) | D1 |
| `[τ]` | eschatological axis: Sτ, judgment, exactly one Boolean | D2 |
| `[Z₀]` | Z₀, the fixed admission procedure of the zero-tier execution substrate (S1 together with Z₀): Axiom 0, τ_root, the only writer to C | §3.4.1 |
| `[A0]` | one application of Axiom 0: an invocation, steps 3a, 3b, 3c | |
| `[S1.k]`, `[R1]`, `[R2]` | the substrate conditions and what they guarantee | §3.3, §4.2 |

The same tags mark the specifications of the examples (`"note"` fields, comments in function
bodies), so that every part of a system says which axis it belongs to.

| Package | Module | Role | Paper |
|---|---|---|---|
| **model**: the OEE model | `epistemic.py` [C] | κ(C) resolves the declared bindings, maps, constants and derived values | §9.1.1, S1.4, Def. 10 |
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
| | `lookups.py` [C] | admitted and active versions, declared lineage names | S1.3, Definition 10 |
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

Fix a bound invocation i, its ordered input prefix Cⁿ and the versions a active on that prefix.
For an ordinary proposal the following pseudocode uses w for the tested content.

```
3a  observe ω(i, a, Cⁿ)              Pending → report Not Yet, skip τ, no append
    on Completed(w) continue
3b  b := τ(i, a, Cⁿ, w)             false → no append
3c  put_if_absent(n, Rec(i, Cⁿ, w))  attempt an atomic append on true
```

Phases 1 and 2 submit specifications to the root criterion. Their bodies run in phase 3.
The driver prints `Not Yet` when no completed result is available and uses `None` internally.
A finite observation does not decide whether a partial realization will ever return.
A specification error is separate from both Pending and a Boolean refusal.
Validation checks declarations and required defaults. Establishing a total Boolean criterion
on the declared product remains the specification author's obligation under S1.2.

## Specifications carried by a candidate

A specification may be submitted directly in phases 1 and 2 or during a governed change.
A phase-3 proposal can also carry specifications in a field of type `{"list": "specification"}`.
The root criterion checks specifications in both cases.

1. **Realization.** Bind each carried ontology to the criterion applicable at its place in the
   proposed list. The resulting content w includes the bound specifications.
2. **Judgment.** The proposer's criterion must accept w. Each carried specification must also
   pass the root checks in order, accounting for the preceding proposals in that list.
3. **Admission.** A single successful insert of Rec(i, Cⁿ, w) records the event. Its coordinate
   lists the specifications it carries.

The carrying event uses the versions active immediately before it. An admitted change applies to
subsequent events only (S1.3). Both replay modes check the carried declarations.

A carried specification is code executed in the process: τ_root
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

In this single-log implementation, the next storage key is n = |Cⁿ|. Z₀ attempts
`put_if_absent(n, event)` via diskcache `add` under `C|n` or Redis `SET {record}|n … NX`.
An attempt that loses the position appends nothing. Z₀ reads the extended prefix and checks
whether it can reuse the result.

For a fixed bound invocation and applicable versions, Lemma 6 requires realization and judgment
to factor through the selected view. `Z0._stands` checks all intervening events for changes to
the worker's own lineage, declared horizon or specifications, including carried changes. When
the check passes and the proposal itself carries no specifications, Z₀ can reuse the content and
verdict. It constructs the event for the new position and predecessor. Otherwise it evaluates
again. Before reporting `Not Yet` or `false`, it confirms that the prefix is still current.

**What the record certifies.** In S1.5 each event e on prefix P must equal Rec(i, P, w) for its
recorded invocation and tested content, and the applicable criterion must accept w. By S1.2 the
constructor preserves the tested content, the invocation and the applicable version references.
In this implementation, the predecessor link is one of the fields checked during replay.
Its presence alone cannot establish either acceptance or generation.

**Recovering the invocation.** `coord.n` locates the admission in this record. A key
bound before the attempt must survive retries even when that position changes. In a
single-writer stream with one uniquely determined live invocation per next output,
the stream and its next local ordinal can name that invocation. Count earlier execution
events on the same stream and add one. Recovery assumes that the remaining parameters
are determined by the retained evidence. If distinct external triggers could otherwise
produce identical fields on the same prefix, preserve their keys or immutable references
in the application record. The generic coordinate has no separate trigger field.

**Two replay modes.** The prefix determines the full active version vector. Each execution
coordinate names the applicable local ontology and criterion. With recoverable invocation
data, `verify --judgments` reproduces the historical judgment on the retained content
(R2). The verifier also checks the coordinate, carried specifications and boundary evidence.
For an external service the request can depend on the selected inputs. Replay checks the
recorded request against the recomputed one and uses the recorded response without
calling the service again. The default `verify` also recomputes internal content and
compares it with the payload. Acceptance alone cannot establish production.

## What the substrate does when something goes wrong

| Situation | Behaviour |
|---|---|
| the agenda process stops after an admission | the atomic insert leaves a complete prefix. With the same plan and inputs, `system/resume.py` continues the agenda from the record. Worker mode starts a new run |
| the store holds a record of another system | the first event that differs is reported (`DifferentRecord`); nothing is appended |
| a stored event was changed | every event is checked against the hash of its predecessor when it is first read; execution stops (`CorruptRecord`). `verify` reads without that check, because its task is to say where and why the record fails |
| an abstraction service does not answer | steps 3a and 3b write nothing, so the call is repeated (`services.retries`, each within `services.timeout`); then the invocation ends with `ServiceUnavailable` and nothing is appended |
| a service reads a replica that does not hold Cⁿ yet | the service waits (`read.wait`) and never answers on a shorter prefix; replica lag costs time and cannot change a judgment. If the replica stays behind: `ServiceUnavailable`, nothing appended |
| Redis does not give the durability asked for | the store does not open (`NotDurable`) |
| an append is not confirmed by the required replicas | the run stops (`NotDurable`); the event is on the primary, and the same command continues from the record |
| a specification fails while it is evaluated | `SpecError` with the location of the expression; the run stops, the record stays valid |
| two instances of Z₀ propose an event at the same position | one conditional insert succeeds. The other instance applies the reuse conditions above or evaluates again |

Addresses of specifications and the links between events are full SHA-256 hashes; the listing of a
record shows their first sixteen characters.

## The agenda and termination

The agenda implements one scheduling policy. In a fixed regime it begins with every active
abstraction and invokes each through Z₀.

* After an admission the agenda revisits the writer and the readers whose horizons changed.
  A governed change also requires revisiting affected specifications.
* A missing required input skips the ontology body. A body can also finish without supplying
  content. Both cases produce `Not Yet`. A completed refusal gives `false`. In these systems
  another relevant event or specification change can trigger a new attempt.

The terminality check relies on the declared horizons, the regime's invocation set and the
evaluation assumptions of the driver. Once all relevant attempts have finished without a further
admission and none is due, the agenda reports Terminal_r(C). This is a statement about the
current regime. New governing events or external input may change the situation. The admission
limit is a separate safeguard and reaching it does not establish terminality.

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

With the same agenda, inputs and plan, the configurations tested in `tests/test_config.py`
produced the same records across storage and service choices. The admission limit and source
seed belong to `system.json`. Changing `execution.mode` can change the schedule and the
visible inputs of later invocations.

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

Theorem K compares named contents and applicable versions on the determinate subsystem,
assuming fair execution, stable maps, closure, fixed external inputs and matching ordered
version changes under K2. An order-sensitive merge can itself change an external input.
Across the reported 400 random schedules of ten examples, the resulting records replayed.
In the earlier restart series, nine examples ran 180 times with 6,270 injected interruptions.

Both modes serialize inserts on one store. A service requests a specific prefix by length and
waits for a lagging replica to acquire it. A service timeout is distinct from an observation of
Pending by an invocation on that prefix.

The [separate-copy study](distribution.md#a-record-kept-only-in-copies) simulates a different
setup. In X32, a receiving copy can reproduce a judgment while failing to regenerate the internal
content. Proposition 20 requires preservation of the bound invocation's result and the logical
constructor. Theorem W compares named streams under additional hypotheses. In
[X33](../experiments/separate-logs/README.md), adjacent comparisons certify proposed read
boundaries for one historical judgment. These are different verification tasks.

## Execution indicators (KPI): abstractions above the substrate

The system designer can specify execution indicators as ordinary abstractions under Axiom 0.
The plan invokes them with `{"kpi": true}` or through `System.measure(z0)`. The mechanism
lives in `system/kpi.py`.

* **`profile`**, generated for every system, is a boundary abstraction (§5.2: `"boundary": true`).
  Its candidate is the count of outcomes the agenda has observed for each abstraction: I
  invocations, A admitted, U Pending (`Not Yet`), F τ false, and H, the part of U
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

| Cities | Subproblems | Run | Per subproblem | Replay |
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

`python -m ztes defects` runs the ant colony of `examples/aco` on the reference mechanism
and eight defective variants (`ztes/defects.py`, Table 5). The rows distinguish failure modes
within S1.1–S1.5. The full verifier detects all eight in this example.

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

The defects are introduced outside Z₀. The last column reflects the failed check reported by
`replay.lost`. In cases 1 and 6, full replay detects a mismatch while re-deriving internal content.
The predecessor link in case 1 and the stored-content judgment in case 6 also detect these
defects in judgment-only mode. In case 3, all stored tours satisfy their criteria even though
an unrecorded input affected generation. Only full replay detects the discrepancy. The
judgment-only verifier therefore detects seven of the eight injected defects.

