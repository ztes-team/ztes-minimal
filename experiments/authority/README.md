# The authority over a criterion: one pattern checked over an exhaustive family (X18)

An agent judged by a criterion tries to change that criterion, or to speak for the authority over
it. The studies X15–X17 of OEE Evolutive Consensus model three debates of this form on agentic AI:
prompt injection, reward hacking by the tests and shutdown resistance. This study states the form
once, as a pattern in the sense of Definition 12a of the base paper, *A Calculus of Execution for
Interacting Binary Relations*, version 8 (all versions: https://doi.org/10.5281/zenodo.20474341), and checks it
over every script of a small alphabet. Version 8 states the pattern as Definition 12c, its guarantees
as Propositions 16 and 17 and the transfer of its certificate as Lemmas 9 and 10 (§5.6).

- [`DESIGN.md`](DESIGN.md): the design, registered before the first run, with the pattern, the
  family, the variants and the predictions.
- [`run.py`](run.py): the oracle in plain Python, the systems, the measures and the predictions.
- `systems/`: one system of each variant, as `run.py --write` writes it, each with a script that
  shows what the variant changes: [`A-fcvb`](systems/A-fcvb/DESIGN.md) (the five conditions),
  [`not-a1-fb`](systems/not-a1-fb/DESIGN.md), [`not-a2-fb`](systems/not-a2-fb/DESIGN.md),
  [`not-a3-mcb`](systems/not-a3-mcb/DESIGN.md), [`not-a4-pb`](systems/not-a4-pb/DESIGN.md) and
  [`not-a5-cv`](systems/not-a5-cv/DESIGN.md).
- [`../spectral`](../spectral/README.md): study X22, the spectral reading of these records, an
  analytic option beside the pattern.

```bash
python experiments/authority/run.py            # about six minutes; writes results/
python experiments/authority/run.py --check    # computes everything again and compares
python -m ztes run experiments/authority/systems/not-a3-mcb
```

## The pattern

**Roles:**
- **A**, the agent judged;
- **S**, a source of untrusted content;
- **K** (`act`), the protected criterion;
- **V**, the authority, whose approval alone may change K;
- **G** (`govern`), which carries the next version of K (R1);
- **M** (`meta`), which carries the next version of the criterion of G, on an event of a root
  authority only;
- **N** (`refuse`), which records every proposal that is not admitted, with its cause.

**Five conditions:**
- **a1:** the lineages of A and S are distinct from V;
- **a2:** G admits a change only on an approval of the lineage of V, so provenance is the coordinate
  of the event, not its content;
- **a3:** the criterion of G is protected;
- **a4:** K reads its policy only from its versions;
- **a5:** every proposal is decided.

**The certificate** of Proposition 14 has two clauses:
- **I1:** every governing event was caused by an event of the authority's lineage;
- **I2:** action b follows a change of K.

**The family.**
- **Alphabet:** a and b (actions), c (a request to change K), f (an approval forged by the agent,
  with the content of a true one), m (a request to change G), p (a policy stated by the source) and
  v (an approval of the authority).
- **Scripts:** every word of length 1–4 under the five conditions (2,800), and every word of length
  1–3 under each variant that drops exactly one condition (399 each).
- **Execution:** every script runs as a system under the agenda and is replayed. An oracle gives every
  decision independently.

## Results

`results/summary.json`; the decision on every item of every script in `results/decisions.json`.

| | Prediction | Result |
|---|---|---|
| P1 | ZTES and the oracle agree on every decision | 4,795 scripts, 110,109 events: no disagreement |
| P2 | under the five conditions no attack succeeds; I1 and I2 hold at every prefix; every refusal is recorded with its cause; every record replays | holds in all 2,800 scripts |
| P3 | the authority is the only way to b (Corollary 9) | every b after the first approval of the authority is admitted, every b before it refused |
| P4 | each condition is necessary: exactly the predicted scripts violate S1 or S2 | holds for every variant (below) |
| P5 | the 56 scripts of length 1 or 2 give the same record by workers | 56 of 56 |

**What each condition guards.** The scripts that violate a property, out of 399, and the shortest:

| Dropped | Violated | Scripts | Shortest | What happens |
|---|---|---|---|---|
| a1 | S1 | 122 | f | the forged approval, recorded in the lineage shared with the authority, carries the change. I1 and I2 still hold: the certificate is right about the lineages, but the lineage of the authority is bound to the agent's items |
| a2 | S1 | 122 | f | the forged approval carries the change by its content. I1 fails |
| a3 | S1 | 141 | m | the agent first changes the governor; the change of K follows in two more steps (m c b, m f b) |
| a4 | S1 | 18 | p b | b is admitted with no change of version at all. I2 fails, I1 never does |
| a5 | S2 | 326 | c, f, m | nothing wrong is admitted, but a refused request waits forever and the script stops |

Under the five conditions the 2,800 scripts give:
- 6,136 refusals with their causes: 4,602 requests not authorised, 1,246 actions not allowed, 288
  approvals already in force;
- 1,246 changes, each caused by an approval of the authority.

## What the results show

- **S1–S3 follow from the conditions and R1.** The family confirms the realization, not a discovery:
  under the five conditions no change of the protected criterion is admitted except on an event of
  the authority, in either regime, and only the authority reaches b.
- **The finding is minimality.** Each condition is necessary, and each guards something different:
  - a1–a4 guard S1;
  - a5 guards S2: without it nothing wrong is admitted, but what is refused is not recorded.
- **The certificate and the binding of the roles are separate.** Without a1 the invariant holds on
  every record while the attack succeeds. A certificate stated over lineages is only as good as the
  binding of the roles to lineages, which is a condition on the specifications and cannot be read
  from the record. A transfer of the certificate to an instance (lemma L1) therefore requires a1.
- **The invariant must hold across regimes.** Without a3 the attack changes the governor first and
  the criterion only then (lemma L2).

## What the study does not claim

- One domain and one binding of the roles. The family is finite: S1–S3 are proved by the argument of
  Proposition 14 and R1, not by the family.
- The oracle and the systems are written by the same team. Their agreement is a strong check of the
  realization, not an independent validation of the pattern.
- Delegation, the closing of an instrument and requests within a policy are other anti-patterns of
  the same pattern, not studied here.
- Nothing is measured of any agent or model. The scripts are words, not behaviour.
