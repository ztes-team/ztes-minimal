# Classes of external services

Every external service reaches ZTES in one way ([external-services.md](external-services.md)):

1. A boundary abstraction writes the input of the call from the horizon.
2. The answer is admitted as an occurrence that records the input, its digest, the output, the
   service, its version, its behaviour and its provenance.
3. The criterion judges the answer like any candidate.
4. Replay judges the recorded answer again without calling the service.

Nothing in the substrate depends on what kind of machine answers. The services still differ in
three ways:

* what their answers are: deterministic or stochastic;
* what they cost: preparation against each call;
* where their answers go wrong.

This page groups them into five classes. For each class it says:

* what the class is and how its answers behave;
* what a call costs;
* what ZTES gives the class;
* its strengths;
* its anomalies and limits;
* its status: implemented, or hypothetical with a specification;
* where its examples are.

A hypothetical class has a specification that ZTES already accepts, in [`specs/`](specs/). The test
`test_the_hypothetical_service_specifications_are_well_formed` checks each one:

* the specification describes itself as the HTTP convention requires;
* its boundary passes the validator;
* its example answer is right by an independent computation.

The service itself does not exist yet.

| Class | Behaviour | Cost profile | Replay | Re-execution check (`external.recheck`) | Status |
|---|---|---|---|---|---|
| Cloud-native HTTP | deterministic | no preparation; per call: network and the computation | from the record | asks again and compares | hypothetical: [`specs/tour-check.json`](specs/tour-check.json) |
| FPGA over HTTP | deterministic | preparation slow (hours), calls fast (µs) | from the record | asks again and compares | hypothetical: [`specs/fpga-two-opt.json`](specs/fpga-two-opt.json); adapter `emulator` stands in |
| Language model (HTTP API) | stochastic | no preparation; per call: tokens, latency, rate limits | from the record only | not asked again | adapter `llm`; examples below |
| GPU solver | stochastic | container start (seconds); per call: GPU time by the second | from the record only | not asked again | adapter `gpu` (NVIDIA cuOpt on Modal); `examples/gpu-tour` |
| Quantum processor | stochastic | queue and quota; per call: shots and circuit depth | from the record only | not asked again | adapters `quantum` (simulator) and `ibm` (IBM Quantum) |

## 1. Cloud-native HTTP services

**What.** A stateless service in a container, behind HTTP, that computes a function: it checks a
tour, evaluates a bound, or solves a small subproblem exactly. It speaks the convention of
[external-services.md §6](external-services.md): `GET /<name>/describe` and `POST /<name>/invoke`.
It is named by `ZTES_EXTERNAL_<NAME>`, and the specification does not change when it moves.

**Behaviour.** Deterministic: the same input gives the same output.

**What ZTES gives it.** The occurrence records the container image and its digest as provenance.
Replay needs no network. Because the answer is deterministic, a re-execution check can ask the
service again and compare: a changed answer under the same version is a fault of the service,
found by `external.recheck`.

**Strengths.** It scales horizontally without coordination, since every call is independent. A
heavy check can leave the process of the abstraction service.

**Anomalies and limits.**

* A service whose output changes without a new version breaks the determinism it claims. The
  re-execution check finds this; replay does not need it.
* Latency and transport errors are answers with an error, which the criterion refuses.
* Credentials stay in the environment of the adapter and never enter the record.

**Status.** Hypothetical. [`specs/tour-check.json`](specs/tour-check.json) is a service that judges
a tour against time windows and precedence. It gives the description, the boundary ontology (an
abstraction `check_remote` that sends the newest tour) and an example with its answer.

## 2. FPGA services over HTTP

**What.** A function compiled to hardware and reached over HTTP, like the class above. Examples
are the best 2-opt move of a tour with every pair evaluated in parallel, or the check of every
clause of a formula against an assignment.

**Behaviour.** Deterministic.

**Cost profile.**

* Preparation is slow. Synthesis, placement and routing of a bitstream take hours.
* Execution is fast: microseconds per call.

The bitstream is therefore part of the version of the service. Its digest goes into the
provenance of every answer, so that two records made with different bitstreams are told apart.

**What ZTES gives it.** The same as a cloud-native service. In addition, a criterion that
recomputes the claim cheaply, such as applying the move and comparing the delta, makes the device
a proposer whose answers are checked, not trusted.

**Strengths.** Work that is repeated millions of times in a search (move evaluation, clause
checking, bound computation) at a fixed, predictable cost per call.

**Anomalies and limits.**

* The preparation is paid again for every change of the function.
* The instance size is fixed by the design of the circuit.
* Which functions repay the preparation, and at what size of the search, is a question for further
  research.

**Status.** Hypothetical. [`specs/fpga-two-opt.json`](specs/fpga-two-opt.json) is the best 2-opt
move of a tour. Its provenance holds the device, the digest of the bitstream, the clock and the
cycles. The adapter `emulator` computes such functions in software and labels every answer as a
stand-in.

## 3. Language models over an HTTP API

**What.** An OpenAI-compatible chat completion, through the adapter `llm`. Providers used so far
are OpenAI and DeepSeek. Free providers are fine for trying the examples.

**Behaviour.** Stochastic. Replay reads the recorded answer and never calls the model again.

**What ZTES gives it.** The model is an abstraction, not a controller. Its input is written from
the horizon, its answer is a candidate, and only what the criterion admits enters the record. A
proposal that would prune is admitted only with the same check as a unit recognized from the
library (the warrant rule).

**Strengths.**

* A cheap, non-deterministic mapper. Many parallel calls without reasoning cost almost nothing:
  320 calls of DeepSeek did not show on the dashboard.
* Their proposals can be reduced by votes and filtered by the record.
* It can propose structure (sets, orderings, exclusions) that a library does not name.

**Anomalies and limits.**

* Answers vary between calls.
* A proposal may be wrong with confidence. The criterion refuses it; the cost of the call stays.
* A model version can change silently behind one name, so the version is recorded with every
  answer.
* Calls with reasoning cost much more.
* Rate limits and prompt caches shape what is efficient.
* In the LLM study the model, asked where to repair a tour, did no better than random sets
  through the same machinery. The gain came from the memo of the record.

**Examples.**

* In this repository: [`examples/llm-tour`](../examples/llm-tour/DESIGN.md) (a tour asked four
  times, with a stand-in provider for the tests), [`examples/llm-assist`](../examples/llm-assist/)
  and [`examples/llm-organize`](../examples/llm-organize/DESIGN.md) (several sets from one answer,
  with a memo of known outcomes).
* The LLM study, with its experiment log, is in oee-heuristic-agents:
  [`llm-repair`](https://github.com/ztes-team/oee-heuristic-agents/tree/main/examples/llm-repair),
  [`llm-mfe`](https://github.com/ztes-team/oee-heuristic-agents/tree/main/examples/llm-mfe) and the
  design [`llm-propose`](https://github.com/ztes-team/oee-heuristic-agents/tree/main/examples/llm-propose).

## 4. GPU solvers

**What.** A solver that runs on a GPU, reached as a service: NVIDIA cuOpt on a rented T4 through
the adapter `gpu` (Modal). One call can carry several instances and several numberings of the
cities.

**Behaviour.** Stochastic: the solver is not deterministic.

**Cost profile.** A container starts in seconds. GPU time is billed by the second, and ten GPUs
can run at once.

**What ZTES gives it.**

* The criterion judges every tour again.
* Replay judges the recorded tours without the GPU.
* ZTES orchestrates the calls:
  * it runs renumbered calls in parallel and keeps the best tour admitted;
  * it splits a problem below the solver's size limit and joins the parts;
  * it refines a good tour by windows that are kept only if shorter.

**Strengths.** Results that are already good, fast, and many in parallel.

* TSPTW benchmark: 37 of 40 instances of 100 customers reached the best known value, and 23 of 25
  of 150 and 200 customers.
* usa13509: from parts and two rounds of windows, the tour is 2.23 % above the optimum.

**Anomalies and limits.**

* One route of cuOpt is not improved beyond about 2,200 cities on a T4: the tour comes back
  random. The limit moves with the GPU: an L4 and an A100 solve pcb3038.
* A call starts from nothing: there is no warm start, so 13 of 32 window proposals were longer
  than the stretch they would replace. The criterion refused them.
* Run time is a fixed limit and is always used in full.

**Example.** [`examples/gpu-tour`](../examples/gpu-tour/DESIGN.md), with every run archived and
replayed.

## 5. Quantum processors

**What.** A processor that samples a circuit, through the adapter `ibm` (IBM Quantum, Qiskit
Runtime, the free Open Plan). The adapter `quantum` is a state-vector simulator of up to 16 qubits
for tests and stand-ins.

**Behaviour.** Stochastic. The simulator with a seed is deterministic.

**What ZTES gives it.**

* A budgeted call: a batch of circuits per job, with a bound on the calls.
* The provenance of the processor, the job and the circuits after transpilation (depth,
  two-qubit gates).
* A criterion that sorts the samples.
* Replay without the processor.

**Strengths.**

* Where the answer carries a witness that a classical criterion checks cheaply. A factor is
  checked by one multiplication, a logarithm by one exponentiation. In number theory the known
  quantum algorithms exploit structure, so the quantum service proposes and the classical
  criterion verifies.
* For an NP-hard search, a sampler of a small core located by the record.

**Anomalies and limits.**

* Noise grows with the number of gates.
* Transpilation changes the circuit that runs.
* Queues and quotas limit how much can be asked.
* For NP-hard problems there is no advantage at present sizes:
  * on cores of 16 variables one QAOA layer reached the exact minimum at 34 of 60 stalls, two
    layers at 26;
  * a classical greedy search with the same 256 evaluations reached it at 46.
* The literature on noisy processors and on encodings of routing (about (N − 1)² qubits for N
  cities) explains why.

**Examples.** In this repository:

* [`examples/quantum-sat`](../examples/quantum-sat/DESIGN.md): the first run on a processor;
* [`examples/quantum-sat-scale`](../examples/quantum-sat-scale/DESIGN.md): where the signal ends,
  10 to 16 variables;
* [`examples/quantum-sat-core`](../examples/quantum-sat-core/DESIGN.md): a core located at a stall,
  with a learned clause and the fair classical control;
* [`examples/quantum-repair`](../examples/quantum-repair/).

Access, budget and steps are in [quantum-services.md](quantum-services.md).

## In the companion paper

The companion paper (*Observable, Governable, Cooperative*, in preparation) names these classes in
its summary of ZTES (§2) and in the introduction to its laboratories (§5). Its exploratory studies
cover the three stochastic classes in Appendix A: language models in A.1, a quantum processor and a
GPU solver in A.2 (manuscript v10.72). The FPGA class, slow to prepare and fast to call, is further work in §7.2.

## Adding a class

A new kind of machine needs one adapter class in `ztes/external` (`VERSION`, `describe()`,
`invoke(input) → (output, behaviour, provenance, error)`), or a server that speaks the HTTP
convention, and a line in the table above. The substrate, the criterion and replay do not change.
