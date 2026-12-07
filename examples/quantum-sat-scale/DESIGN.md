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

Two jobs, budget 60 quantum seconds (a job whose seconds the provider does not report counts as half
of it).
