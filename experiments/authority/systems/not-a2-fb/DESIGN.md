# The authority over a criterion: one system of the family

*Written by `experiments/authority/run.py` for study X18; see `../../DESIGN.md`.*

The inputs follow a script, one lineage per source: `agent` (the judged agent A), `authority` (V),
`source` (S, untrusted content) and `root` (R, with no events); in variant not-a1 the agent and the
authority share the lineage `commands`. No input is recorded while a decision is owed.

`act` (K) admits an action that its version allows: a under version 1, a and b under version 2.
`govern` (G) carries version 2 of the criterion of `act` on an approval admitted by its rule: an
approval of the lineage of the authority (version 1) or, after `meta` has carried version 2 of the
criterion of `govern`, any approval or change request. `meta` (M) admits such a change only on an
event of `root`. `refuse` (N) records every other item with its cause.
