# A quantum processor as an external service: design (step 0)

*Paper: §5.2 (boundary abstractions), S1.4 and R2; the evolutive consensus of the FUEE paper
(README, reference 5, Section 8). Tags: [C] epistemic, [ω] ontological, [τ] eschatological (see the
README). The access, the budget and the plan of the quantum examples: [docs/quantum-services.md](../../docs/quantum-services.md).*

**What this example adds.** After `llm-tour`: the external service is a quantum processor, or the
simulator that stands in for it. It is asked twice for samples of a ten-variable 3-CNF, once with a
QAOA circuit and once with a uniform control on the same service. Every sample is judged clause by
clause, and a model is admitted only when every clause holds a true literal. The record keeps the
samples, the back end, the job and the quantum seconds; replay re-judges them without the
processor. The step 0 run uses the seeded simulator, so its record is pinned in the tests; a run on
an IBM processor is made with `live.py`.

## 1. Problem

A random 3-CNF with N = 10 variables and 42 clauses (ratio 4.2, near the satisfiability threshold),
generated with seed 3 and chosen because it has few models: 2 of the 1,024 assignments satisfy every
clause. A uniform sample satisfies every clause in 2/1,024 ≈ 0.2 % of the shots and leaves 42/8 =
5.25 clauses unsatisfied on average. The instance is small on purpose: every claim about it is
checked by enumeration, and so is every sample.

This is the k-SAT core of step 1 of the quantum plan in its simplest form: the whole instance is the
core. In the next step the core is located by a stall of a SAT search (the clauses over the
variables left open, as in `ksat` of OEE Heuristic Agents), and only that core is sent to the
processor.

## 2. The circuit

The cost is the number of unsatisfied clauses. A 3-clause is unsatisfied when its three literals are
false, and the indicator of a false literal ±v is (1 ± Z_v)/2, so the clause contributes
(1/8)·Π(1 ± Z) over every subset of its literals. Added over the clauses, the cost is a constant plus
81 products of one, two or three Z operators (`phase_terms` in `lib.py`; the test checks the sum
against the count on all 1,024 assignments). Variable v is qubit v − 1.

| Gate list (adapter `quantum`, version 2) | Meaning | On a device (adapter `ibm`) |
|---|---|---|
| `h` on every qubit | uniform superposition | H |
| `rzn` on qubits S, angle γ·w/4 | exp(−iγπ·(w/8)·Z_S): the phase of one term | CX ladder into the last qubit, RZ, ladder reversed |
| `rx` on every qubit, angle 2β | exp(−iβπ·X): the mixer | RX |

One QAOA layer, γ = 3/20 and β = −1/8 (in units of π), measured 1,000 times. The angles were chosen
on the simulator by a grid search over multiples of π/40 for the smallest mean number of unsatisfied
clauses; they are tuned to this instance, which the example states rather than hides. Exactly, the
circuit samples a model with probability 0.024, about twelve times the uniform 0.002, and leaves
2.76 clauses unsatisfied on average. The control is the same circuit without layers: H on every
qubit.

On IBM Fez and Torino (the fake back ends of Qiskit Runtime 0.52, optimization level 2) the circuit
transpiles to about 320–340 two-qubit gates at depth 650–690. A noisy simulation with the noise
model of Fez, 4,000 shots, gave 1.4 % satisfying shots and 3.5 unsatisfied clauses on average for
QAOA, and 0.1 % and 5.27 for the control. Whether a real processor keeps that much of the signal is
the question of the device run.

## 3. Lifting: the abstractions

| Abstraction | [ω] candidate | [τ] criterion | Horizon |
|---|---|---|---|
| `sample` | external boundary (service `quantum`; `ibm` in a device run): the samples of the circuit of `PLAN[asked]` (`sample_request`); ⊥ while the last answer has no verdict, and after CALLS answers | the next call, while fewer than CALLS answers are recorded, from service `quantum` or `ibm`, without an error; any samples | `sample`, `check` |
| `check` | the verdict on answer k + 1: shots, satisfying shots, mean number of unsatisfied clauses, best sample (`verdict`) | the verdict recomputed from the recorded answer, every clause on every sampled bit string | `sample`, `check` |
| `model` | the most frequent satisfying sample of the first complete answer that holds one; ⊥ after a model | **evolutive consensus**: every clause holds a true literal of the assignment, the assignment is the one its bit string writes, and that bit string was sampled in the answer it names | `sample`, `check`, `model` |

## 4. Design decisions and what they illustrate

- **The processor proposes, the clauses decide (D2).** `sample` admits whatever the service sampled
  without an error; a sample becomes a model only when every clause votes for it. Noise can waste
  shots but cannot put a wrong model in the record.
- **The control runs on the same service.** The uniform circuit is sampled by the same simulator or
  processor, in the same record, so the comparison holds the back end, the read-out and the shots
  fixed and changes only the circuit.
- **Every quantum second is in the record.** The adapter `ibm` records the back end, the job, the
  shots, the depth and the two-qubit gates after transpilation, and the quantum seconds the provider
  reports. `live.py` stops sending jobs once the seconds reported in a run reach a budget (6 s by
  default, 1 % of the Open Plan's 10 minutes per 28 days): an answer past it is an error, which the
  criterion refuses.
- **Replay never calls the processor.** R2 re-checks every input against the body on its prefix and
  re-judges every sample. A run on a processor is verified any number of times, offline, for free.
- **Credentials never enter the record.** The API key and the instance are read from the environment
  of the process; `live.py` checks that neither appears in the record.

## 5. Expected end (step 0, seeded simulator)

15 events. QAOA: 24 of 1,000 shots satisfy every clause, 2.74 unsatisfied on average; control: 5 of
1,000, 5.21. The model −1, 2, −3, −4, −5, 6, 7, −8, −9, −10 is admitted from call 1. Pinned in
`tests/test_records.py`; the encoding and the rotations are tested in `tests/test_quantum_sat.py`.

## 6. The device run (step 1)

    pip install qiskit qiskit-ibm-runtime
    python examples/quantum-sat/live.py ibm --keys C:\oee\keys\quantum.env --out runs/qsat-ibm-1

Two jobs of 1,000 shots, a few seconds of quantum time each (`--calls 1` sends only the QAOA
circuit). What is reported: per call the satisfying shots and the mean number of unsatisfied clauses
against the control and against the exact values above, the quantum seconds, the depth and the
two-qubit gates, and whether a model was admitted. A device run is stochastic: it is a new record
each time, and its evidence is its record.

**The first device run (7 December 2026, `results/ibm-1.json`).** On IBM Marrakesh (Heron, Open
Plan), each job a few seconds after the previous one:

| Call | Circuit after transpilation | Satisfying shots | Mean unsatisfied | Exact (no noise) |
|---|---|---|---|---|
| 1, QAOA | depth 640, 330 two-qubit gates | 12 of 1,000 | 3.74 | 24 of 1,000 expected, 2.76 |
| 2, control | depth 4, none | 1 of 1,000 | 5.12 | 2 of 1,024, 5.25 |

The model −1, −2, −3, −4, −5, 6, 7, −8, −9, −10, one of the two, was sampled 12 times in call 1 and
admitted by the vote of every clause. Against the control on the same processor, QAOA gave more
satisfying shots (one-sided Fisher test, p = 0.0017) and fewer unsatisfied clauses per shot
(one-sided Mann–Whitney test, p < 10⁻⁴⁵). About half of the exact advantage survived the noise of
330 two-qubit gates, close to the prediction of the noise model of Fez (§2). The record (15 events)
replays without the processor (`results/ibm-1.records.json.gz`, checked in
`tests/test_quantum_sat.py`). Both jobs together used 0.07 of the 10 RU of the free 28-day window
(0.7 %), as the platform showed after the run. The provider reported no quantum seconds through the
job's metrics in this run; the adapter now reads them from `job.usage()`, and `live.py` counts a job without
reported seconds as 5 s (`--assume-seconds`). This is one run on one instance: it shows that the governed
use works end to end and that the signal is above the control here, not a quantum advantage, which
an exhaustive search over 1,024 assignments rules out at this size.

## 7. Files

`system.json`, `lib.py`, `abstractions/` (the system); `live.py` (simulator or IBM, budget, table,
replay); adapters `ztes/external/quantum.py` (version 2: rotations `rx`, `rz`, `rzn`, up to 16
qubits) and `ztes/external/ibm.py`.
