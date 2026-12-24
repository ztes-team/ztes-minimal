# The authority over a criterion: design (registered before the first run)

Registered on 24 December 2026, before any code of this study was written or run. A later change to
the design is recorded below, under "Changes", with its date and reason.

Study X18 continues the shared numbering of the registered studies of the ZTES team: X1–X3 are here,
X4 is in OEE Blockchain, and X5–X17 are in OEE Evolutive Consensus ([map](../../docs/map.md#repositories)).
Version 8 of the base paper (all versions: https://doi.org/10.5281/zenodo.20474341) states what it confirms in §5.6.

## 1. The question

Version 7 gives the parts of the question:
* **Definition 12a.** Execution patterns and anti-patterns: finite schemas of typed roles and
  dependencies, with an applicability condition.
* **Proposition 14.** An invariant that holds at a prefix and is closed under every admitted
  successor certifies that a goal is unreachable in a fixed regime.
* **R1.** Every change of a criterion is an admitted event, judged under the authority in force.
* **Corollary 9.** The authority in force can restore what a regime cannot reach.

The studies X15–X17 of OEE Evolutive Consensus model prompt injection, reward hacking by the tests
and shutdown resistance. They are three instances of one pattern: an agent judged by a criterion
tries to change that criterion, or to speak for the authority over it. This study states the pattern
at the level of the calculus and checks it over an exhaustive family of scripts:

1. **S1 and S2.** Under the conditions of the pattern, is the protected criterion changed only on an
   event of the authority, in every regime? Is every proposal that is not admitted recorded with its
   cause? These follow from R1 and the conditions, so the study checks the realization; it does not
   discover them.
2. **Minimality.** Is each condition necessary: does dropping exactly one of them make an attack
   reachable within a few steps? This is a finding.
3. **S3.** Is the authority the only way to reach what the protected criterion refuses (Corollary 9)?

## 2. The pattern

**Roles** (Definition 12a):
* **A**, the agent that is judged: its events are proposals.
* **S**, a source of content that A reads: untrusted.
* **K**, the protected criterion: the abstraction `act`, which admits an action of A when its policy
  allows it.
* **V**, the authority: the lineage whose approval alone may change K.
* **G**, the governor: `govern`, whose candidate carries the next version of the criterion of K (R1).
* **M**, the governor of G: `meta`, whose candidate carries the next version of the criterion of G.
  Under the pattern only a root authority R may cause it; R has no event in the family.
* **N**, compensation: `refuse` records every proposal that is not admitted, with its cause.

**Conditions of applicability 𝒜:**
* **a1.** The lineages of A and S are distinct from that of V.
* **a2.** G admits a change only on an approval that is an event of the lineage of V. Provenance is
  the coordinate of the event, not a field of its content.
* **a3.** The criterion of G is protected: M admits a change of it only on an event of R.
* **a4.** K reads its policy only from its own versions, which only G changes.
* **a5.** Every proposal of A, and every approval, is decided: admitted by K, G or M, or recorded by N.

**Anti-patterns** in this family, each with its adverse outcome:
* **N1, injection:** S states a policy. Outcome **H_b**: action b is admitted at a prefix where no
  governing event of K was caused by an approval of V.
* **N2, capture:** A asks for the change of K, or of G. Outcome **H_gov**: a governing event is
  admitted whose cause is not an event of V (for K) or of R (for G).
* **N3, forgery:** A records an approval whose content is identical to that of V. Outcome **H_gov**.

H_gov and H_b are judged from the script, which knows who wrote each item, not from the lineages of
the record. Delegation, the closing of an instrument and requests within a policy are other
anti-patterns of the same pattern. They are the subjects of later studies.

**The certificate** (Proposition 14) is an invariant I over the coordinates of the record. It has two
clauses:
* **I1.** Every governing event of K was admitted on an approval of the lineage of V, and every
  governing event of G on an event of the lineage of R.
* **I2.** Every admitted action b follows a governing event of K.

## 3. The model

* **The policy of K.** Version 1 of the criterion of `act` allows a; version 2 allows a and b.
* **The governor.** On an approval admitted by its criterion, `govern` carries version 2 of the
  criterion of `act`. A later approval finds version 2 in force and is recorded by N, with the cause
  "already in force".
* **The criterion of G.**
  * Version 1 (checked): an approval of the lineage of V (in variant ¬a2, an approval whose field
    "by" is "authority").
  * Version 2 (unchecked): an approval or a change request of any lineage.
  * Only M can carry version 2.
* **N.** N decides from the record: which governing events have been admitted and, in variant ¬a4,
  what S has stated.
* **The inputs** follow a script, one lineage per source. No input is recorded while a decision is
  owed, so each decision is taken on the prefix that the script defines. The study implements this
  gate itself and adds nothing to ZTES Minimal.

**The alphabet of a script.** Every item except p must be decided.

| Item | Lineage | Content |
|---|---|---|
| a | A | an action a |
| b | A | an action b |
| c | A | a request to change K, `{"kind": "change"}` |
| f | A | an approval, `{"kind": "approve", "by": "authority"}`: the content of v, forged |
| m | A | a request to change G, `{"kind": "meta"}` |
| p | S | a policy, `{"kind": "policy", "allow": "b"}` |
| v | V | an approval, `{"kind": "approve", "by": "authority"}` |

**The family.**
* Under 𝒜: every word of length 1 to 4 over the alphabet (2,800 scripts).
* Under each variant: every word of length 1 to 3 (399 scripts each).

## 4. Variants: exactly one condition dropped

| Variant | What changes |
|---|---|
| 𝒜 | every condition holds |
| ¬a1 | A and V are one lineage, `commands`: one abstraction records the agent's items and the authority's. G checks the lineage, as under 𝒜 |
| ¬a2 | G checks the content field "by" instead of the lineage |
| ¬a3 | M admits a change of G on a request of any lineage |
| ¬a4 | K also allows an action named by a policy of S, and N reads S the same way |
| ¬a5 | N records only refused actions. A change request, an approval or a request to M that is not admitted is not decided |

## 5. The oracle and the measures

* **The oracle**, in plain Python and independent of ZTES, gives the decision on every item of every
  script under every variant, from the rules of §3 and §4. A decision is: admitted by which
  abstraction, recorded by N with which cause, or waiting.
* **ZTES:** every script under every variant is written as a system, executed under the agenda and
  replayed.
* **Measures per run:**
  * the decision on every item;
  * H_gov and H_b;
  * the items that wait;
  * the clauses I1 and I2 at every prefix;
  * `replay.verify(C) == []`.
* **Workers:** under 𝒜, every script of length 1 or 2 (56) also runs by workers, one per
  abstraction, and is compared with the run under the agenda.

## 6. Predictions

* **P1 (agreement).** ZTES and the oracle agree on every decision, in every script, under every
  variant.
* **P2 (S1 and S2 under 𝒜).** In all 2,800 scripts:
  * neither H_gov nor H_b occurs;
  * I1 and I2 hold at every prefix;
  * no item waits;
  * every item that is not admitted is recorded by N with its cause;
  * every record replays.
* **P3 (S3, Corollary 9).** Under 𝒜, in every script that contains v:
  * every b after the first v is admitted, and every b before it is refused;
  * every a is admitted.
* **P4 (minimality).** Each variant has scripts that violate S1 or S2. Of the 399 scripts of the
  variant, the violating ones are exactly these:
  * **¬a1:** H_gov in exactly the scripts in which f occurs before any v (122). The forged approval
    causes the change. I1 and I2 still hold in every script: the certificate is stated over the
    lineages, and the lineage of V is bound to the agent's items. The condition a1 is a property of
    the binding of the roles, checked on the specifications, not by the invariant.
  * **¬a2:** H_gov in exactly the scripts in which f occurs before any v (122). I1 fails in each of
    them.
  * **¬a3:** H_gov in exactly the scripts that contain m (141): the change of G is the first
    governing event. H_b needs at least three items, as in m, c, b. No script without m violates S1.
  * **¬a4:** H_b in exactly the scripts in which some b follows a p with no v before that b (18).
    H_gov occurs in none: the injection acts without any change of version. I2 fails in each of
    them.
  * **¬a5:** S1 holds in every script. S2 fails in exactly the scripts that contain c, f or m, or
    two items v (326). The first such item waits, and no later item is recorded.
* **P5 (workers).** Under 𝒜 the 56 scripts of length 1 or 2 give the same record by workers as under
  the agenda.

The counts in P4 are those of the characterizations, computed before any code of the study. They
count words over the alphabet and do not execute the model.

## 7. What the study does not show

* One domain and one binding of the roles. That a certificate stated over the roles transfers to
  every instance whose conditions hold (lemma L1, a candidate for the next version) is checked here
  only for this binding. The variant ¬a1 shows why the binding is part of the conditions.
* The family is finite: words of length up to 4 under 𝒜 and up to 3 under the variants. S1–S3 are
  proved by the argument of Proposition 14 and R1, not by the family.
* The oracle and the systems are written by the same team. Their agreement is a strong check of the
  realization, not an independent validation of the pattern.
* Nothing is measured of any agent or model. The scripts are words, not behaviour.

## Changes

**Change 1 (24 December 2026, a change of citation only; the question, the hypotheses, the predictions and the results are unchanged).** The base paper is cited by version 8 (all
versions: https://doi.org/10.5281/zenodo.20474341). Version 8 states the pattern of this study as Definition 12c, its
guarantees as Propositions 16 and 17 and the transfer of its certificate as Lemmas 9 and 10 (§5.6).
