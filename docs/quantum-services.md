# Quantum processors as external services: design note (draft)

*Status: step 0 done. The adapter `quantum` of [external services](external-services.md) is a
state-vector simulator (version 2: rotations, up to 16 qubits); the adapter `ibm` runs the same gate
list on an IBM Quantum processor. The first example,
[`examples/quantum-sat`](../examples/quantum-sat/DESIGN.md), runs on the seeded simulator and is
pinned; its first device run (IBM Marrakesh, 7 December 2026) is archived with the example. The second,
[`examples/quantum-repair`](../examples/quantum-repair/DESIGN.md), is a design.*

## 1. What ZTES offers a quantum processor, and what it does not

A quantum processor enters ZTES as every other external service does: a boundary abstraction whose
ontology computes the input from the horizon and whose answer is recorded as an occurrence (input,
its SHA-256, output, service, version, behaviour `stochastic`, provenance, error). τ judges the
decoded answer like any candidate. A refused answer leaves no event. Replay (R2) re-checks the input
against the body and re-judges the recorded answer without calling the device, so a run that used
a processor once can be verified any number of times for free.

What this buys:

- **Noise is never admitted unchecked.** A sample that decodes to an infeasible tour, or to a tour no
  shorter than the incumbent, is refused by the criterion; the processor proposes, the criterion
  decides (D2).
- **Every quantum second is accounted for in the record.** The provenance holds the device, the
  shots and the time the provider reports; a KPI can sum them, and τ can refuse a call that would
  exceed a declared budget.
- **The call is located.** Horizons decide when the processor is asked (after a stall, past a
  tolerance), so it is asked for one bounded subproblem, not for the whole instance.

What it does not buy: ZTES adds no computational power (base paper §4.5), and nothing here claims a
quantum advantage. At the sizes a free plan can run, the subproblems are small enough that a classical
exhaustive search also solves them. The example is about **governed, budgeted and verified use** of a
processor inside a search, measured against a classical control, not about speed.

## 2. Access, as of December 2026

| Service | Free access | Can ZTES call it from a program? |
|---|---|---|
| IBM Quantum Platform, Open Plan | up to 10 minutes of runtime per 28-day window, measured while circuits execute (not while queued); one-time offer of 180 minutes for 12 months to users who used 20 minutes in a year | yes, with an API key (Qiskit Runtime, Sampler primitive); no session mode on the Open Plan |
| D-Wave Leap, self sign-up trial | one minute of solver access per month | **no**: self sign-up trial accounts get no API token, only demos; programmatic access needs a paid plan or the Leap Quantum LaunchPad (3-month trial by application) |
| Simulators (`quantum` adapter, Qiskit Aer) | unlimited | yes; the control arm |

An IBM account: sign up at quantum.cloud.ibm.com, create (or keep) an instance of the Open Plan in
the region us-east, copy its CRN, create an API key on the dashboard, and put both in a keys file
outside every repository (`IBM_QUANTUM_TOKEN=…`, `IBM_QUANTUM_INSTANCE=…`).

Free minutes are small: a sampler job with a few thousand shots of a shallow circuit takes on the
order of seconds of runtime, so one percent of a monthly Open Plan window (6 s) is one or two such
jobs. The design therefore asks the processor rarely and only for a subproblem that a stall has
located.

## 3. The examples

**First: `quantum-sat` (step 0 done).** A ten-variable 3-CNF with two models, sampled with one QAOA
layer and with a uniform control on the same service; every sample is judged clause by clause, and a
model is admitted only when every clause votes for it. The problem maps to n qubits (one per
variable), not k² as the tour below, so its circuit is the shallowest that carries a real search:
about 330 two-qubit gates after transpilation for an IBM Heron. Two jobs of 1,000 shots are about
1 % of the free window. Design, exact values and the noisy prediction:
[DESIGN.md](../examples/quantum-sat/DESIGN.md). Its next step locates the core by a stall of a SAT
search, as in `ksat` of OEE Heuristic Agents.

**Second: a located quantum repair of a tour (`quantum-repair`, design).**

The setting is that of `examples/llm-organize`: a tour with time windows and precedence, stuck at
a local optimum that the repair of ZTES (take cities out, put them back, local search) does not
leave.

| Relation | Kind |
|---|---|
| stuck tour ↦ window of k consecutive positions where the tour is to be reordered | located by a diagnosis (random, a language model, or experience) |
| window ↦ QUBO: x[c][p] = 1 if city c of the window takes position p, one-hot penalties, travel cost between consecutive positions and to the fixed neighbours, window penalties | function (deterministic, recorded with the input) |
| QUBO ↦ samples (bit strings) | **external service** `quantum` (stochastic) |
| samples ↦ decoded orders of the window, feasible ones spliced into the tour | function |
| spliced tour ↦ admissible | τ: feasible, shorter than the stuck tour, recomputed |

Size: k cities give k² binary variables (k = 5: 25, k = 6: 36). That fits a gate-based device only
with a shallow QAOA and fits an annealer easily; at these sizes the control (exhaustive search over
the k! orders, 120 or 720) is exact and nearly free. The questions the example can answer honestly
are therefore:

1. Does a processor's sample, once judged, ever give a repair the classical control also finds, and
   at what share of the samples? (the noise floor of the device, measured inside a search)
2. How much of the free budget does one located call use, and does τ keep the run correct under
   any answer, including garbage? (governance and accounting)
3. How does the record look when the same run is replayed without the device? (R2)

Arms: classical exhaustive window (control), simulator (`quantum` adapter, seeded), IBM device
(Open Plan). The device arm runs a handful of calls in total.

## 4. Steps

1. Done: adapter `ibm` (same input and output as `quantum`, a Sampler on a named or the least busy
   IBM back end, key from the environment, never recorded; the provenance holds back end, shots, job
   id, depth, two-qubit gates and reported quantum seconds).
2. Done: `examples/quantum-sat` on the seeded simulator, pinned in `tests/test_records.py`;
   `live.py` stops sending jobs past a budget of quantum seconds (6 s by default).
3. Done: the first device run of `quantum-sat` (`live.py ibm`): QAOA 12 of 1,000 satisfying shots against 1 for the control on the same processor.
4. Done: `examples/quantum-sat-scale` on IBM Fez, 10 to 16 variables in two batch jobs: the signal
   stays above the control at every size and falls from 62 % to 24 % of the exact improvement; error
   suppression did not help.
5. Done on the simulator: [`examples/quantum-sat-core`](../examples/quantum-sat-core/DESIGN.md), the
   k-SAT core located by a stall of WalkSAT, with an exact enumeration that proves the minimum and
   learns a clause; on IBM Kingston and Marrakesh QAOA reached the core minimum at all 8 stalls of
   two runs, the uniform control at 4.
6. Then: `examples/quantum-repair` (system, QUBO builder,
   decoder, criterion), simulator arm first; a budget constant and a KPI of quantum seconds in the
   system, so that τ itself refuses a call past the budget.

## 5. Ideas kept for later

- An agent in the manner of `vns-adaptive` that escalates from classical repair to a language model
  and then to the processor only when returns in the record exceed a tolerance.
- After a successful processor repair, a language model reads the record before and after and
  proposes a deterministic rule (a carried ontology version), judged like any carried specification.
  Whether such rules generalise is an empirical question.
- Larger windows (k = 8 to 10, 64 to 100 variables) where exhaustive search over k! orders becomes
  noticeable but dynamic programming over subsets still solves the window exactly; any claim about a
  processor there needs that control.
