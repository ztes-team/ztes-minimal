# lineage-chain: a lineage of ten generations

The growing record of Part B of the lineage study (`experiments/lineage`, X3). Each generation
begins under the rule that the previous one installed, and ends with a governing event that installs
the next rule. The grounds of the newest rule therefore reach back to the first specification:
§6.9 of the base paper (version 7), the open problem "Successive inheritance" of its §10.3.

Generation h (h = 1, …, 10) records four events:

| Abstraction | Event | Reads |
|---|---|---|
| `observe` | o_h, a boundary observation, one draw below 10 (seed 301) | the counts of `observe` and `steward`: one observation per generation, after the rule of the generation is in force |
| `result` | ρ_h = {h, o, pass}: whether o_h reaches the threshold T of the rule in force | the latest observation and the counts of `observe` and `result` |
| `anticipate` | a_h = {h, next, passed}: the threshold of the next rule, from the schedule `SCHED` | the latest result and the counts of `result` and `anticipate` |
| `steward` | γ_{h+1}, a governing event that carries version h + 1 of the criterion and the ontology of `result`, with the threshold that a_h names | the latest anticipation and the counts of `anticipate` and `steward` |

- **The rule.** Version h of `result` has the threshold `SCHED[h − 1]`; versions 2 to 11 are the
  files `criterion.v2.json` … `ontology.v11.json`, which reuse the bodies of version 1 with their own
  constant `T`. The plan records only version 1. The steward carries the others, two by two, through
  the constant `CHANGE`.
- **The authority in force** is the criterion of `steward`, version 1. It admits a change only after
  an anticipation, only of `result`, and only with the threshold the anticipation names.
- **The record.** It has 49 events: the genesis, eight specifications, and four events in each of
  the ten generations. Under the agenda the generations follow one another without interleaving.
- **Schedules.** `observe` is a boundary abstraction whose occurrence is drawn at every invocation,
  also at one its criterion refuses. Under workers the observations, and the results that read them,
  can therefore differ. The steward installs the same ten rules, and every generation completes
  (`expect.any_schedule`).

`generate.py` in the parent directory writes this system; it keeps this file and the `expect` of
`system.json`.
