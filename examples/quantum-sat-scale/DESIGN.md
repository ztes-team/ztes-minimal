# How the signal of a quantum processor changes with size: design

*Paper: §5.2, S1.4 and R2; the evolutive consensus of the FUEE paper (README, reference 5, Section
8). After [`quantum-sat`](../quantum-sat/DESIGN.md), with the same encoding, abstractions and
criteria; the plan of the quantum examples: [docs/quantum-services.md](../../docs/quantum-services.md).*

**Why this example.** The first device run of `quantum-sat` (10 variables) kept about half of the
exact advantage of one QAOA layer over uniform sampling. The question that decides when a located
call to a processor is worth making is how that changes as the core grows, and whether the error
suppression that the provider offers at no extra charge (dynamical decoupling, Pauli twirling) moves
the limit. One run answers it for a fraction of the free window, because a job carries a batch of
circuits: the cost of a job is mostly its overhead, not its shots.

## 1. Instances

Random 3-CNFs at ratio 4.2 (m = round(4.2 n)), the first seed with one to four models:

| n | m | Seed | Models | Uniform: satisfying share | Uniform: mean unsatisfied | QAOA (γ, β) | Exact QAOA: satisfying | Exact QAOA: mean unsatisfied | Two-qubit gates on Fez |
|---|---|---|---|---|---|---|---|---|---|
| 10 | 42 | 3 | 2 | 0.0020 | 5.250 | (−3/20, 1/8) | 0.0241 | 2.759 | 321 |
| 12 | 50 | 1 | 1 | 0.00024 | 6.250 | (−7/40, 1/8) | 0.0064 | 3.511 | 472 |
| 14 | 59 | 2 | 4 | 0.00024 | 7.375 | (−1/5, 1/8) | 0.0107 | 3.948 | 752 |
| 16 | 67 | 3 | 4 | 0.00006 | 8.375 | (−1/5, 1/8) | 0.0056 | 4.765 | 890 |

The angles (in units of π) minimise the exact mean number of unsatisfied clauses over multiples of
π/40, on the simulator; they are tuned to each instance. The instance of 10 variables is that of
`quantum-sat`. The two-qubit gates are counted after transpilation for the fake back end of IBM Fez
(Qiskit Runtime 0.52, optimization level 2). The noise model of Fez, 4,000 shots, gave for 10
variables 65 satisfying shots (1.6 %, uniform 0.2 %) and 3.47 unsatisfied on average, and for 12
variables 18 (0.45 %, uniform 0.024 %) and 4.51; the larger two were not simulated with noise.

## 2. The two calls

| Call | Job | Circuits | Options |
|---|---|---|---|
| 1 | plain | QAOA and the uniform control for each of the four instances (8) | none |
| 2 | suppressed | QAOA for each of the four instances (4) | dynamical decoupling (XY4), twirling of gates and measurements |

Every circuit is measured 2,000 times. The control is run in the plain job only: H on every qubit
has no two-qubit gates, so suppression has nothing to act on.

## 3. Abstractions

As in `quantum-sat`, with a batch in place of one circuit:

| Abstraction | [ω] candidate | [τ] criterion |
|---|---|---|
| `sample` | external boundary: one call per job, the circuits of `JOBS[asked]` in one batch (`batch_request`) | the next call, from service `quantum` or `ibm`, without an error |
| `check` | per circuit: shots, satisfying shots, mean unsatisfied, best (`batch_verdict`) | recomputed from the recorded answer, every clause on every sample |
| `model` | one per instance, in order: the most frequent satisfying sample of the first complete answer that holds one | every clause of the instance votes for it; sampled for that instance in the answer it names |

## 4. What is measured

For each instance and job: satisfying shots and mean unsatisfied clauses, against the uniform
control on the same processor and against the exact values above. Reported, not tested against a
threshold: the size at which the QAOA shots stop differing from the control (one-sided Fisher test
on satisfying shots and Mann–Whitney test on unsatisfied clauses per shot, per instance, Holm's
adjustment over the instances), and the difference that suppression makes at each size. The quantum
seconds and the RU used are recorded.

## 5. Expected end (seeded simulator)

18 events; a model of each of the four instances, all from call 1. Pinned in `tests/test_records.py`.

## 6. Run on a processor

    python examples/quantum-sat-scale/live.py ibm --keys C:\oee\keys\quantum.env --out runs/scale-ibm-1

Two jobs, budget 60 quantum seconds (a job whose seconds the provider does not report counts as 5 s,
`--assume-seconds`).

**The first run (7 December 2026, IBM Fez, `results/ibm-1.json`).** Both jobs ran; the record (18
events) replays without the processor (`results/ibm-1.records.json.gz`, checked in
`tests/test_quantum_sat.py`).

| n | Two-qubit gates | Plain QAOA: satisfying of 2,000 | Control | Uniform expected | Plain QAOA: mean unsatisfied | Control | Exact QAOA | Suppressed QAOA: satisfying, mean |
|---|---|---|---|---|---|---|---|---|
| 10 | 337 | 9 | 4 | 3.9 | 3.79 | 5.34 | 2.76 | 15, 4.07 |
| 12 | 478 | 2 | 0 | 0.5 | 5.35 | 6.31 | 3.51 | 0, 5.08 |
| 14 | 711 | 2 | 0 | 0.5 | 6.48 | 7.37 | 3.95 | 2, 6.77 |
| 16 | 868 | 3 | 0 | 0.12 | 7.47 | 8.35 | 4.77 | 0, 7.83 |

- **The signal is there at every size, and it falls with the gates.** Plain QAOA leaves fewer clauses
  unsatisfied per shot than the control on the same processor at every size (one-sided Mann–Whitney,
  p from 10⁻¹⁰⁶ at 10 variables to 10⁻²⁷ at 16; all four stand after Holm's adjustment). Of the
  exact improvement over uniform sampling it kept 62 % at 10 variables, 35 % at 12, 26 % at 14 and
  24 % at 16.
- **A model of every instance was sampled and admitted**, each by the vote of every clause, all from
  the plain job; at 16 variables 3 satisfying shots against 0.12 expected from uniform sampling
  (binomial, p = 0.0003). Satisfying shots are too rare at this number of shots for the Fisher test
  against the control to be significant at any single size (p = 0.13 to 0.25).
- **Error suppression did not help.** With dynamical decoupling and twirling the mean was worse at
  10, 14 and 16 variables and better at 12; at 10 variables it gave more satisfying shots (15 against
  9). One run on one processor: what suppression does here is not settled.
- **Against the first run**, the same instance of 10 variables gave 1.2 % satisfying shots on IBM
  Marrakesh and 0.45 % here on Fez: the processor matters as much as the circuit.

For a located call this means: up to about 16 variables (about 900 two-qubit gates) a processor
still samples better than chance and can hit a model that uniform sampling would almost never
produce, but it keeps a quarter of the advantage that the circuit has without noise. The provider
reported no quantum seconds through the job; the platform showed 0.10 RU for the plain job (8
circuits, 16,000 shots) and 0.07 RU for the suppressed one (4 circuits, 8,000 shots), against 0.03 RU
for each single-circuit job of 1,000 shots in `quantum-sat`: a circuit in a batch, with twice the
shots, cost about 0.4 of a circuit sent alone, a shot about a fifth. After both examples 9.76 of the 10 RU of the window remained.

**The plain job on three processors (7 December 2026, `results/processors-1.json`).** The same job,
an hour later, on IBM Marrakesh, Kingston and Fez (Torino was not available to the Open Plan). Share
of the exact improvement over uniform sampling that plain QAOA kept, with the earlier Fez run:

| n | Marrakesh | Kingston | Fez | Fez, earlier |
|---|---|---|---|---|
| 10 | 0.63 | 0.63 | 0.56 | 0.62 |
| 12 | 0.50 | 0.54 | 0.47 | 0.35 |
| 14 | 0.36 | 0.15 | 0.17 | 0.26 |
| 16 | 0.29 | 0.38 | 0.19 | 0.24 |

QAOA left fewer clauses unsatisfied than the control at every size on every processor (one-sided
Mann–Whitney, p from 10⁻¹⁰⁴ to 10⁻¹¹). The signal falls with size on every processor, but not
evenly: from about 0.6 at 10 variables to between 0.15 and 0.4 at 14 and 16, and the spread between
processors, and between two runs on the same one, is as large as the step from 14 to 16 variables.
Satisfying shots at 10 variables: 26, 42 and 17 of 2,000 (control 2 to 5); at 16 variables a model
was sampled on Kingston and Fez, none on Marrakesh. Each job used 0.10 to 0.11 RU; the records
replay without the processors (`results/*-1.records.json.gz`).
