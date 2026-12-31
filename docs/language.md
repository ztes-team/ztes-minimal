# The ZTES language: a reference

This page gives everything a person writes for ZTES as a grammar on one page. The
[guide](writing-a-system.md) explains why each part exists and how to use it, step by step. This
page answers one question quickly: what may stand here?

The page has two parts, and the line between them matters:

| | Part I. The ZTES core | Part II. Proposed constructs |
|---|---|---|
| What | the calculus and the files the substrate executes | structures for adaptive programs: patterns, anti-patterns, matches, analogies, adaptive transformations |
| Checked by | the substrate itself (τ_root, the validator, Z₀, replay) | the criteria a system writes; the substrate sees ordinary events |
| Fixed? | the same for every system and domain | recommended forms, which a domain may extend with its own fields |
| Sections | Layer 1 (semantics), 2 (system), 3 (specification), 4 (body language) | P1–P5 |

A pattern is not part of the core: ZTES has no construct for it and needs none. Part II gives
patterns and analogies a prescribed structure because adaptive transformations are built on them, so
that writing an adaptive program becomes, as far as possible, a formal task.

A system of Part I is written in nested files:

```
system/                          Layer 2  the system         system.json, abstraction.json
  system.json
  lib.py                         Layer 4  helper functions   (body language)
  abstractions/<name>/
    abstraction.json             Layer 2  declarations of one abstraction
    criterion.v1.json            Layer 3  a specification    τ: judges a candidate
    criterion.v1.py              Layer 4  its body, as a function (optional)
    ontology.v1.json             Layer 3  a specification    ω: proposes a candidate
    ontology.v1.py               Layer 4  its body, as a function (optional)
```

Each section of Layers 2–4 has the same four parts: the **grammar**, the **smallest example**, the
**rules the grammar cannot express**, and **who checks them** (file and function). Every file of
`examples/` is checked against these grammars by `tests/test_language.py`, together with the
machine-readable form in [`docs/schema/`](schema). The same test checks that every construct of the
grammar is executed by some system; the few that no example needs are run by the test system
[`tests/systems/grammar`](../tests/systems/grammar/DESIGN.md).

## Notation

The files are JSON, so the grammar is written over JSON values rather than characters:

| Notation | Meaning |
|---|---|
| `a ::= …` | `a` is defined as … |
| `x \| y` | either |
| `x?` | optional; in an object, a key that may be left out |
| `x*`, `x+` | zero or more, one or more |
| `{ k: X, … }` | a JSON object with these keys |
| `{ name: X }*` | a JSON object with keys chosen by the author, each value an X |
| `[ X* ]` | a JSON array of X |
| `"…"` | a JSON string with exactly this text |
| `name` | a string of letters, digits, `_` and `-`, starting with a letter |
| `expr` | a JSON string that holds one expression of the body language (Layer 4) |
| `json` | any JSON value |
| `note?` | `note: string`, a comment for the reader, removed before recording (JSON has none) |

The Python grammar in Layer 4 uses the same signs over Python text.

**In an editor.** The schemas in [`docs/schema/`](schema) give completion and errors while a file is
typed. VS Code applies them to every `system.json`, `abstraction.json` and specification file of this
repository by itself (`.vscode/settings.json`); other editors take the same mapping by file name.

**Rules and messages.** The rows of each table "Rules beyond the grammar" are numbered: L2-1 is the
first rule of Layer 2. A message of `python -m ztes check`, of the validator or of τ_root ends with
the rule it breaks, for example `… needs a default (τ is total) [rule L3-1]`; `[rule L3]` alone
means the grammar of Layer 3 itself (`ztes/model/rules.py`).

---

# Part I. The ZTES core

## Layer 1. The semantics: what every system means

Layers 2–4 are what a person writes. Layer 1 is what every system means, whatever its files say. It
is abstract syntax: no file has this form, and each rule names the construct of Layers 2–4 that
realizes it. The terms are those of the base paper; the [glossary](glossary.md) maps them to the
code.

```
record        C    ::= ⟨ e₀, …, eₙ₋₁ ⟩                     (* Cⁿ: the prefix of length n *)
event         e    ::= ⟨ coord, payload ⟩                  (* coord includes n and the predecessor link *)
coord              ::= genesis
                     | spec(A, role, k)                    (* a specification event *)
                     | exec(A, carries*)                   (* an admitted candidate *)
role               ::= criterion | ontology

abstraction   A    ::= ( R, Sω, Sτ )                       (* a directory abstractions/<A>/ *)
ontology      Sω   :  Cⁿ ⇀ candidate                       (* partial: ⊥ when there is no candidate *)
criterion     Sτ   :  Cⁿ × candidate → { true, false }     (* total *)
sources       L(A) ::= the union of "from" in Sω and Sτ
horizon       EH   ::= events on L(A) in admission order
view          Vis  ::= selection from EH for the invocation

outcome            ::= admitted                            (* one exec event is appended *)
                     | refused                             (* τ is false; nothing is appended *)
                     | pending(horizon | body)             (* ω = ⊥; τ is not called *)
```

| Rule | Statement | Realized by |
|---|---|---|
| [**Axiom 0**](glossary.md#the-record-and-the-two-relations) | For a live, bound invocation on Cⁿ, append Rec exactly once on completion with accepted content. Use the active versions and include the root checks for carried specifications. | `substrate/z0.py` |
| [**τ_root**](glossary.md#the-record-and-the-two-relations) | Every specification is judged before it is recorded: well formed (Layers 3–4), the next version of its lineage, an ontology bound to the active criterion. | `substrate/governance.py` |
| [**R1, governed revision**](glossary.md#the-record-and-the-two-relations) | A new version becomes active only by an admitted event: a `govern` step, or specifications carried by a candidate that the proposer's criterion admits. Earlier judgments keep their versions. | `govern` (Layer 2), `{ list: "specification" }` (Layer 3) |
| [**R2, verification replay**](glossary.md#the-record-and-the-two-relations) | At zero-based position n, recover the invocation, tested content and versions active on Cⁿ. Reproduce the judgment there. See [invocation recovery](substrate.md#atomic-append). | `python -m ztes verify` (`substrate/replay.py`) |
| [**Boundary**](glossary.md#the-record-and-the-two-relations) | An occurrence from the environment becomes a fact only by admission. Replay reads the record, never the source. | `"boundary": true`, `sources`, `external` |
| [**Theorem K**](glossary.md#execution-order-and-termination) | Named contents and applicable versions agree for a determinate subsystem under [the hypotheses of §5.3](distribution.md#scheduling-reuse-and-replay-on-a-single-record). Availability alone does not establish stability. | Depends on the system and the executions compared |

The code prints the outcome `pending` as `Not Yet` (counted as U); the base paper reserves *Not Yet*
for the status of a goal ([the outcome of one invocation](glossary.md#the-outcome-of-one-invocation)).

---

## Layer 2. The system: `system.json`

### Grammar

```
system         ::= { system:          name,
                     title?:          string,
                     abstractions:    [ name+ ],               (* also the initial agenda order *)
                     types?:          { name: type }*,
                     constants?:      { name: json }*,
                     derived?:        { name: expr }*,         (* over constants and lib.py *)
                     bindings?:       { name: binding }*,      (* Layer 3 *)
                     kpi?:            name,                    (* the KPI abstraction; not in abstractions *)
                     sources?:        { name: source }*,       (* occurrences of boundary abstractions *)
                     plan?:           [ step+ ],
                     expect?:         expect,
                     admission_limit?: integer }

abstraction    ::= { types?: { name: type }*, constants?: { name: json }*,
                     bindings?: { name: binding }* }           (* abstractions/<name>/abstraction.json *)

step           ::= { phase: 1 | 2, note? }                     (* record all criteria | all ontologies *)
                 | { phase: 3, max_admissions?: integer, note? }   (* execute *)
                 | { govern: [ spec_ref+ ], note? }            (* record new versions *)
                 | { kpi: true, note? }                        (* compute the indicators *)

spec_ref       ::= "<abstraction>/criterion.v<k>" | "<abstraction>/ontology.v<k>"

type           ::= "integer" | "rational" | "boolean" | "text" | "json" | "specification"
                 | name                                        (* a declared type *)
                 | { list: type }
                 | { record: { field: type }* }

source         ::= { random: { seed: integer, size: integer, below: integer } }

expect         ::= { events?: integer,
                     states?: { name: "closed" | "wait" | "wait-external" }*,
                     values?: { name: [ json* ] }*,
                     last?:   { name: { field: json }* }*,
                     any_schedule?: { events?, values?, last?, note? },
                     note? }
```

### Example

The systems that use each construct of this layer: [the index](constructs.md#layer-2).

[`examples/sqrt2/system.json`](../examples/sqrt2/system.json), shortened:

```json
{
  "system": "sqrt2",
  "abstractions": ["lower", "upper"],
  "bindings": {
    "lower": {"from": "lower", "select": "last", "type": "rational", "default": "1"},
    "upper": {"from": "upper", "select": "last", "type": "rational", "default": "2"}
  },
  "plan": [{"phase": 1}, {"phase": 2}, {"phase": 3, "max_admissions": 2},
           {"govern": ["lower/criterion.v2", "upper/criterion.v2"]}, {"phase": 3}],
  "expect": {"events": 16, "states": {"lower": "closed", "upper": "wait"}}
}
```

### Rules beyond the grammar

| | Rule | Checked by |
|---|---|---|
| <a id="L2-1"></a>L2-1 | Every name in `abstractions` has a directory `abstractions/<name>/` with `criterion.v1` and `ontology.v1`, and the system has a `DESIGN.md`. | `python -m ztes check` (`system/checks.py`) |
| <a id="L2-2"></a>L2-2 | Declarations in `abstraction.json` override those of the same name in `system.json`, for that abstraction only. | `authoring.py` |
| <a id="L2-3"></a>L2-3 | A `derived` expression uses only constants, the library and earlier derived values. It is computed once per specification version. | `validation.py` |
| <a id="L2-4"></a>L2-4 | Without a `plan` the plan is `[{phase: 1}, {phase: 2}, {phase: 3}]`. | `system/system.py` |
| <a id="L2-5"></a>L2-5 | `govern` names files that exist and are the next version of their lineage. | τ_root (`substrate/governance.py`) |
| <a id="L2-6"></a>L2-6 | A `sources` entry names a boundary abstraction (Layer 3). Its seed belongs to the run, not to a specification. Replay reads the recorded draws. | `system/sources.py` |
| <a id="L2-7"></a>L2-7 | `admission_limit` (default 10,000) bounds one phase-3 step. | `system/agenda.py` |
| <a id="L2-8"></a>L2-8 | Other keys are left to the system, for example reference data of an experiment. The substrate does not read them. | — |

---

## Layer 3. A specification: `criterion.v<k>.json`, `ontology.v<k>.json`

A criterion τ must yield a Boolean on its entire declared product. Validation checks the
declaration and defaults. The author must establish the remaining semantic obligation,
including safe use of empty selections. An ontology ω proposes content or returns `None`
when it has no proposal. The file name gives the abstraction, role and version.

### Grammar

```
criterion      ::= { inputs:  { context: context,
                                candidate: { name: name, type: type, note? } },
                     returns?:   "boolean",                    (* filled in if left out *)
                     total?:     true,                         (* filled in if left out *)
                     constants?: { name: json }*,
                     body?:      body,                         (* or criterion.v<k>.py *)
                     body_file?: string,                       (* the body of another version *)
                     recorded?,                                (* below *)
                     note? }

ontology       ::= computed | boundary

computed       ::= { inputs:   { context: context },
                     returns:  type,
                     partial?: true,                           (* filled in if left out *)
                     requires?: { lineage: integer | name }*,  (* events that must exist first *)
                     constants?: { name: json }*,
                     body?:    body,                           (* or ontology.v<k>.py *)
                     body_file?: string,
                     criterion?: spec_ref,                     (* recorded form: filled in if left out *)
                     recorded?,
                     note? }

boundary       ::= { boundary: true,                           (* the candidate is an occurrence *)
                     inputs:   { context: context },
                     returns:  type,
                     external?: { service: name, calls?: integer | name },
                     body?:    body,                           (* only with external; or ontology.v<k>.py *)
                     note? }

recorded       ::= abstraction?: name, role?: role, version?: integer,   (* must match the file name *)
                   library?: string, derived?: { name: json }*           (* normally copied by the substrate *)

context        ::= [ name* ]                                   (* names of declared bindings *)
                 | { name: binding | name }*                   (* in place, or a declared one *)

binding        ::= { from:     lineage | [ lineage+ ],
                     select:   "last" | "first" | "one" | "all" | "count" | "exists" | "map",
                     type?:    type,                           (* default "json" *)
                     where?:   expr,                           (* a filter over x *)
                     default?: json,                           (* for last, first, one *)
                     key?:     expr,  value?: expr,            (* for map *)
                     window?:  integer | name,                 (* for all *)
                     frozen?:  boolean,                        (* for all *)
                     note? }

lineage        ::= name | "$self"                              (* an abstraction, or external *)

body           ::= { name: expr }*                             (* in order; one is "result" *)
```

### Example

The systems that use each construct of this layer: [the index](constructs.md#layer-3).

[`examples/sqrt2/abstractions/lower`](../examples/sqrt2/abstractions/lower):

```json
{
  "note": "[τ] admits a lower bound of the cut: w² < 2, strictly inside the current interval",
  "inputs": {"context": ["lower", "upper"], "candidate": {"name": "w", "type": "rational"}},
  "body": {"result": "w * w < 2 and lower < w < upper"}
}
```

```json
{
  "note": "[ω] the midpoint, defined only if it lies below √2; ⊥ otherwise",
  "inputs": {"context": ["lower", "upper"]},
  "returns": "rational",
  "body": {"m": "(lower + upper) / 2", "result": "m if m * m < 2 else None"}
}
```

### Rules beyond the grammar

| | Rule | Checked by |
|---|---|---|
| <a id="L3-1"></a>L3-1 | A criterion declares `total: true` and supplies a `default` for every binding with `select` equal to `last`, `first` or `one`. | `validation.py` |
| <a id="L3-2"></a>L3-2 | An ontology's body yields its proposal or `None` (⊥). A criterion's body yields `True` or `False`. | `model/ontological.py`, `model/eschatological.py` at evaluation |
| <a id="L3-3"></a>L3-3 | The union of `from` over both active specifications declares the lineages whose events form the horizon. A lineage outside the system is external. | `model/epistemic.py`, `substrate/lookups.py` |
| <a id="L3-4"></a>L3-4 | A `where` uses `x`, constants and bindings declared before it. For a `map` or a `frozen` binding, `key`, `value` and `where` use no other binding, because the result is kept in the index. | `validation.py` |
| <a id="L3-5"></a>L3-5 | `key` is required for `map`. `window` and `frozen` belong to `all`. Two events with the same key are an error. | `validation.py`, `model/epistemic.py` |
| <a id="L3-6"></a>L3-6 | `requires` belongs to a computed ontology. | `validation.py` |
| <a id="L3-7"></a>L3-7 | A boundary ontology has no body unless it is external. An external one has a body that computes the input of the service, and it returns the record of an occurrence. | `validation.py` |
| <a id="L3-8"></a>L3-8 | A record type has at most one field of type `{ list: "specification" }`: the field in which a candidate carries specifications. | `validation.py`, `substrate/governance.py` |
| <a id="L3-9"></a>L3-9 | Version k+1 follows version k. An ontology is bound to the criterion active when it is recorded. | τ_root (`substrate/governance.py`) |
| <a id="L3-10"></a>L3-10 | Each body name used is an input, a constant, a derived value, a library function, an earlier body name or a SAFE function. | `validation.py` |
| <a id="L3-11"></a>L3-11 | A name is defined once in a specification: no derived value, binding, candidate or body expression takes the name of a constant, a derived value, a binding, the candidate, a library function or a SAFE function. The address of a specification is computed with its keys sorted, so it does not record their order; with every name defined once, a different order either gives the same values or uses a name before it is defined, which L2-3, L3-4 and L3-10 refuse. | `validation.py` |

**The recorded form.** Before phase 1 every file is expanded into a self-contained form, and only
that form is recorded, addressed and replayed. The substrate fills in `abstraction`, `role` and
`version` from the path, the defaults marked above, the `criterion` an ontology is bound to, and the
`constants`, `derived` values and `library` functions the specification uses. `python -m ztes design
SYSTEM --full` prints the recorded form (`system/authoring.py`).

---

## Layer 4. The body language: a subset of Python

A body is written in one of two forms, and both use the same names:

* **expressions**: the object `body` of Layer 3, whose named expressions are evaluated in order
  and whose `result` is the value;
* **a function**: one `def` in `<role>.v<k>.py` next to the JSON, whose parameters are its
  inputs.

Helper functions shared by several specifications go into `lib.py` and follow the rules of a
function.

### Grammar

The grammar is that of Python 3.12, restricted as follows.

```
function       ::= "def" NAME "(" [ NAME ( "," NAME )* ] ")" ":" block
                                                   (* plain parameters: no defaults, *, **, decorators *)
block          ::= NEWLINE INDENT statement+ DEDENT

statement      ::= target "=" expr                 (* also a, b = … and d[k] = … *)
                 | target ":" expr "=" expr        (* annotated assignment *)
                 | target augop expr               (* += -= *= //= … *)
                 | "if" expr ":" block ( "elif" expr ":" block )* [ "else" ":" block ]
                 | "for" target "in" expr ":" block [ "else" ":" block ]
                 | "return" [ expr ]
                 | "pass" | "break" | "continue"
                 | expr                            (* e.g. xs.append(x) *)

expr           ::= a Python expression without "lambda", "yield", "await"
                   (comprehensions, conditional expressions, f-strings and := are allowed)

call           ::= SAFE "(" args ")" | LIBRARY_FUNCTION "(" args ")"
                 | expr "." NAME "(" args ")"      (* a method of the value: xs.append, d.get, s.split *)

SAFE           ::= "Fraction" | "gcd" | "isqrt" | "floor" | "ceil" | "abs" | "min" | "max"
                 | "sum" | "len" | "sorted" | "range" | "all" | "any" | "prod" | "set"

library        ::= function+                       (* lib.py *)
```

Not allowed anywhere: `while`, `try`, `with`, `raise`, `import`, `global`, `nonlocal`, `class`,
a nested `def`, `lambda`, `yield`, `await`, `del`, `assert`, `match`.

### Example

The systems that use each construct of this layer: [the index](constructs.md#layer-4).

[`examples/factorization/abstractions/factor`](../examples/factorization/abstractions/factor),
`ontology.v1.py`, shortened:

```python
def omega(n, primes, prev):
    if n == prev["n"]:
        return None                    # already factored: ⊥
    g = gcd(n, prev["n"])
    ...
    return {"n": n, "factors": sorted(from_cert + from_primes),
            "reused": prev["n"] if g > 1 else 0, "gcd": g}
```

### Rules beyond the grammar

| | Rule | Why | Checked by |
|---|---|---|---|
| <a id="L4-1"></a>L4-1 | Every name read is a parameter, a local variable, a SAFE function, a library function, or `None`, `True`, `False`. | No I/O, clock or randomness: the result depends only on the record (S1.2). | `language.problems` |
| <a id="L4-2"></a>L4-2 | No name or attribute begins with `_`. | No way into the interpreter. | `language.problems` |
| <a id="L4-3"></a>L4-3 | A function does not call itself. A library function calls only those written before it. | Every body terminates. Together with `for` over finite values, there is no unbounded loop. | `language.problems`, `language.library_problems` |
| <a id="L4-4"></a>L4-4 | Iterate over `sorted(…)`, not over a set of strings. | The order of a set of strings changes between processes. | the author |
| <a id="L4-5"></a>L4-5 | `a / b` on integers is a float, which is no ZTES type. Write `Fraction(a, b)` or `a // b`. | Exact, platform-independent values. | the type check of the result |
| <a id="L4-6"></a>L4-6 | A specification receives a copy of the library functions it uses, and of those they use. | The recorded form is self-contained and R2 replays it unchanged. | `authoring.py` |

These are rules of discipline, checked before a specification is recorded. They are not a
security sandbox (`language.py`).

**Both forms obey the same rules.** An expression, in a body, a derived value, a `where`, a `key`
or a `value`, may not contain `lambda`, `yield` or `await`, nor a name or attribute that begins
with `_` (`language.expression_problems`, applied by `validation.py`).

| Expression | Allowed? |
|---|---|
| `m if m * m < 2 else None` | yes |
| `sorted(x * x for x in xs if x)` | yes |
| `{'n': k, 'd': den['d']}` | yes |
| `(lambda t: t)(x)` | no: `lambda` |
| `x.__class__` | no: an underscore |

### Is this body allowed?

| Body | Allowed? |
|---|---|
| `def f(xs):` / `return sorted(x * x for x in xs if x)` | yes |
| `def f(p):` / `a, b = p` / `return Fraction(a, b)` | yes |
| `def f(xs):` / `ys = []` / `ys.append(len(xs))` / `return ys` | yes |
| `def f(xs):` / `for x in xs: break` / `return 0` | yes |
| `def f(x):` / `while x: x -= 1` / `return x` | no: `while` |
| `def f(x=1):` / `return x` | no: a default value |
| `def f(x):` / `return f(x)` | no: it calls itself |
| `def f(x):` / `print(x)` / `return x` | no: `print` is not a SAFE function |
| `def f(x):` / `return x.__class__` | no: an underscore |
| `def f(x):` / `g = lambda t: t` / `return g(x)` | no: `lambda` |
| `def f(x):` / `import math` / `return x` | no: `import` |

Each cell is a function, one line per `/`. `tests/test_language.py` runs every row of this table through the checker.

---

# Part II. Proposed constructs for adaptive programs

Nothing in this part is a construct of the core. To the substrate, a pattern is an admitted value
like any other, a match is an event, and an adaptive transformation is an ordinary governed change
(R1) carried by a candidate. What this part adds is a **prescribed structure**: the fields each
construct carries and what its criterion must check, so that an adaptive program can be written,
read and audited in the same way in every domain.

| Construct | What it is | Built from (Part I) |
|---|---|---|
| P1. Predicate | a boolean condition over what a specification sees | a body expression (Layer 4) |
| P2. Pattern, anti-pattern | a schema of typed roles with an applicability condition, derived from admitted evidence | an abstraction whose values have the type `Pattern` |
| P3. Match | the use of a pattern at a later prefix, or the recorded reason it did not apply | an event of the type `Match` |
| P4. Analogy | two events made comparable through a common abstraction | an event of the type `Analogy` |
| P5. Adaptive transformation | a change of the active specifications justified by a pattern | a candidate of the type `Adaptation` that carries specifications (R1) |

The types are in [`docs/schema/constructs.types.json`](schema/constructs.types.json) in the type
language of Layer 2: copy the ones a system needs into its `types`. A domain extends them by giving
`content`, `applicability`, `bind` or `transferred` a type of its own instead of `json`. The other
fields keep their names, so a reader of any domain finds the same structure.

## Grammar

```
P1  predicate    ::= expr                                       (* boolean; Layer 4 *)

P2  pattern      ::= { ref:           text,
                       kind:          "pattern" | "anti-pattern",
                       roles:         [ { name: text, type: type }* ],
                       applicability: json,                     (* the data of the condition *)
                       test:          text,                     (* the library function that decides it *)
                       versions:      { abstraction: integer }*,   (* the versions it was built under *)
                       evidence:      [ event_ref+ ],           (* the admitted events it comes from *)
                       origin:        "predefined" | "discovered" | "transferred",
                       warrant:       "certified" | "empirical" | "conventional",
                       scope:         json,                     (* states, instances, versions it holds for *)
                       goal:          text,                     (* anti-pattern: the outcome it is adverse to *)
                       certificate:   json,                     (* anti-pattern: what licenses an exclusion *)
                       content:       json }                    (* the domain part *)

P3  match        ::= { ref: text, pattern: event_ref, prefix: integer,
                       bind: json,                              (* role → event_ref *)
                       applies: boolean,
                       reason: text }                           (* why not, when applies is false *)

P4  analogy      ::= { ref: text, source: event_ref, target: event_ref,
                       via: name,                               (* the common abstraction B *)
                       reduce_source: spec_ref, reduce_target: spec_ref,   (* declared, deterministic *)
                       image_source: json, image_target: json,
                       analogous: boolean,                      (* images equal or equivalent in B *)
                       transferred: json }                      (* what the target may now check *)

P5  adaptation   ::= { ref: text, pattern: event_ref, match: event_ref,
                       authority: spec_ref,                     (* the criterion in force that judges it *)
                       specifications: [ specification+ ] }     (* carried: the new versions (R1) *)

event_ref        ::= text                                       (* the address or ref of an admitted event *)
```

`test` names a function of the library of the systems that use the pattern. The body language has
no way to call a function by its name, so the ontology that uses a pattern calls that function
directly; `test` tells the reader and the criteria which one it is.

## What each criterion must check

| Construct | Its criterion admits it only if | Why |
|---|---|---|
| Pattern | every `evidence` event is admitted and in the horizon; the pattern is recomputed from them, or checked independently (e.g. exhaustively over a finite domain) | a pattern is a claim about admitted evidence, not an opinion |
| Anti-pattern used for a certified exclusion | the active criterion checks the certificate at the proposal prefix for every continuation excluded within the stated scope | Proposition 4.3 of the companion paper requires a sound check for the stated goal |
| Match | `prefix` is the current one, `bind` names visible events, the pattern's `versions` agree with the active ones, and `applies` equals the result of `test` | a match must satisfy the applicability condition (companion paper, Definition 4.1) |
| Analogy | the events come from distinct abstractions, both declared deterministic reductions to B are recomputed and `analogous` records equality or equivalence as specified by B. The target checks `transferred` against its own premises | Section 4.2 of the companion paper distinguishes comparison from permission to reuse a result |
| Adaptation | `authority` is the criterion in force, the pattern and match are admitted, and `applies` is true | R1: a rule changes only by a judgment of the authority in force |

## What the warrant permits

| Warrant | May order or weight candidates | May certify an exclusion for the stated goal |
|---|---|---|
| certified | yes | yes, if a sound check succeeds at this prefix within the stated scope |
| empirical | yes | no. A zero weight that removes a candidate counts as an exclusion |
| conventional | yes | no. A design may prescribe a cut, but that convention alone gives no guarantee of preserving an optimum |

Admission proves that the recorded candidate satisfied the active criterion. A domain
guarantee also requires a sound criterion for that claim. For example, an empirical
rule may lower a candidate’s priority. Removing it while preserving an optimum
requires evidence sufficient for that stronger claim (Propositions 4.3–4.4).

## The life of an adaptive change, in events

```
observe ──▶ diagnose ──▶ publish pattern ──▶ match at a later prefix ──▶ adapt (R1) ──▶ use
 exec        exec          exec: Pattern       exec: Match                 exec: Adaptation   the new
 events      citing them   citing the          (applies, or the reason     carrying the new   version
                           diagnosis           it does not)                specifications     acts
```

Each arrow is one admission, so every step has an address, a version and a replayable judgment.
An audit can start from any later result and follow it back to the observations that changed how it
was searched for.

## Where the constructs are executed today

| Construct | Executed in | Note |
|---|---|---|
| Predicate | every criterion and every `where` | core |
| Pattern, the whole life above | [`examples/computability/factorization-patterns`](../examples/computability/factorization-patterns) | its types (`Diagnosis`, `Pattern`, `Change`) predate this structure: `diagnosis_ref` is the evidence, the residue signature is the applicability, `Change` is the adaptation |
| Certified anti-pattern | `examples/ksat` in oee-heuristic-agents (learned clauses); tsp-anomaly G3–G7 there | native protocol for the TSP |
| Empirical pattern | tsp-anomaly G12, G13 in oee-heuristic-agents | native protocol |
| Structural lookup | [`examples/computability/structural-memoization`](../examples/computability/structural-memoization) | a stored result matched to a new state |
| Analogy | ksat-sym in oee-heuristic-agents: a checked permutation transfers a clause image | the general form P4 is not yet used by an example of this repository |

`tests/test_language.py` checks that the types of `constructs.types.json` are valid ZTES types and
that a value of each decodes.

---

## Where to go next

* [The guide](writing-a-system.md): the same parts with their reasons and with longer examples.
* [The glossary](glossary.md): the terms of the papers (Axiom 0, horizon, Pending, τ_root, R2).
* [`docs/schema/`](schema): the grammars of Layers 2 and 3 as JSON Schema, for editors and tools, and
  the types of Part II.
* [The index of constructs](constructs.md): the systems that use each construct of Part I.
