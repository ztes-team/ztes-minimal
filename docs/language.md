# The ZTES language: a reference

This page gives everything a person writes for ZTES as a grammar on one page. The
[guide](writing-a-system.md) explains why each part exists and how to use it, step by step. This
page answers one question quickly: what may stand here?

A system is written in three nested layers, and each section below covers one of them:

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

Layer 1, the OEE core the files are executed by, and Layer 5, patterns, predicates and analogies
written in this language, are in preparation.

Each section has the same four parts: the **grammar**, the **smallest example**, the **rules the
grammar cannot express**, and **who checks them** (file and function). Every file of `examples/`
is checked against these grammars by `tests/test_language.py`, together with the machine-readable
form in [`docs/schema/`](schema).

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
                     kpi?:            name,                    (* the system's KPI abstraction *)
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

| Rule | Checked by |
|---|---|
| Every name in `abstractions` has a directory `abstractions/<name>/` with `criterion.v1` and `ontology.v1`, and the system has a `DESIGN.md`. | `python -m ztes check` (`system/checks.py`) |
| Declarations in `abstraction.json` override those of the same name in `system.json`, for that abstraction only. | `authoring.py` |
| A `derived` expression uses only constants, the library and earlier derived values. It is computed once per specification version. | `validation.py` |
| Without a `plan` the plan is `[{phase: 1}, {phase: 2}, {phase: 3}]`. | `system/system.py` |
| `govern` names files that exist and are the next version of their lineage. | τ_root (`substrate/governance.py`) |
| A `sources` entry names a boundary abstraction (Layer 3). Its seed belongs to the run, not to a specification. Replay reads the recorded draws. | `system/sources.py` |
| `admission_limit` (default 10,000) bounds one phase-3 step. | `system/agenda.py` |
| Other keys are left to the system, for example reference data of an experiment. The substrate does not read them. | — |

---

## Layer 3. A specification: `criterion.v<k>.json`, `ontology.v<k>.json`

A criterion τ judges a candidate on a prefix of the record, and its answer is total. An ontology ω
proposes a candidate, or ⊥ (`None`) when it has none yet. The file name gives the abstraction,
the role and the version.

### Grammar

```
criterion      ::= { inputs:  { context: context,
                                candidate: { name: name, type: type, note? } },
                     returns?:   "boolean",                    (* filled in if left out *)
                     total?:     true,                         (* filled in if left out *)
                     constants?: { name: json }*,
                     body?:      body,                         (* or criterion.v<k>.py *)
                     body_file?: string,                       (* the body of another version *)
                     note? }

ontology       ::= computed | boundary

computed       ::= { inputs:   { context: context },
                     returns:  type,
                     partial?: true,                           (* filled in if left out *)
                     requires?: { lineage: integer | name }*,  (* events that must exist first *)
                     constants?: { name: json }*,
                     body?:    body,                           (* or ontology.v<k>.py *)
                     body_file?: string,
                     note? }

boundary       ::= { boundary: true,                           (* the candidate is an occurrence *)
                     inputs:   { context: context },
                     returns:  type,
                     external?: { service: name, calls?: integer | name },
                     body?:    body,                           (* only with external *)
                     note? }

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

| Rule | Checked by |
|---|---|
| A criterion is total: every binding with `select` `last`, `first` or `one` has a `default`. | `validation.py` |
| An ontology's body yields its candidate or `None` (⊥). A criterion's body yields `True` or `False`. | `model/ontological.py`, `model/epistemic.py` |
| The union of `from` over both specifications of an abstraction is its **event horizon**. A lineage that is not an abstraction of the system is external. | `model/epistemic.py` |
| A `where` uses `x`, constants and bindings declared before it. For a `map` or a `frozen` binding, `key`, `value` and `where` use no other binding, because the result is kept in the index. | `validation.py` |
| `key` is required for `map`. `window` and `frozen` belong to `all`. Two events with the same key are an error. | `validation.py`, `model/epistemic.py` |
| `requires` belongs to a computed ontology. | `validation.py` |
| A boundary ontology has no body unless it is external. An external one has a body that computes the input of the service, and it returns the record of an occurrence. | `validation.py` |
| A record type has at most one field of type `{ list: "specification" }`: the field in which a candidate carries specifications. | `validation.py`, `substrate/governance.py` |
| Version k+1 follows version k. An ontology is bound to the criterion active when it is recorded. | τ_root (`substrate/governance.py`) |
| Each body name used is an input, a constant, a derived value, a library function, an earlier body name or a SAFE function. | `validation.py` |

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

call           ::= SAFE "(" args ")" | LIBRARY_FUNCTION "(" args ")" | expr "." NAME "(" args ")"

SAFE           ::= "Fraction" | "gcd" | "isqrt" | "floor" | "ceil" | "abs" | "min" | "max"
                 | "sum" | "len" | "sorted" | "range" | "all" | "any" | "prod" | "set"

library        ::= function+                       (* lib.py *)
```

Not allowed anywhere: `while`, `try`, `with`, `raise`, `import`, `global`, `nonlocal`, `class`,
a nested `def`, `lambda` (in a function), `yield`, `await`, `del`, `assert`, `match`.

### Example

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

| Rule | Why | Checked by |
|---|---|---|
| Every name read is a parameter, a local variable, a SAFE function, a library function, or `None`, `True`, `False`. | No I/O, clock or randomness: the result depends only on the record (S1.2). | `language.problems` |
| No name or attribute begins with `_`. | No way into the interpreter. | `language.problems` |
| A function does not call itself. A library function calls only those written before it. | Every body terminates. Together with `for` over finite values, there is no unbounded loop. | `language.problems`, `language.library_problems` |
| Iterate over `sorted(…)`, not over a set of strings. | The order of a set of strings changes between processes. | the author |
| `a / b` on integers is a float, which is no ZTES type. Write `Fraction(a, b)` or `a // b`. | Exact, platform-independent values. | the type check of the result |
| A specification receives a copy of the library functions it uses, and of those they use. | The recorded form is self-contained and R2 replays it unchanged. | `authoring.py` |

These are rules of discipline, checked before a specification is recorded. They are not a
security sandbox (`language.py`).

**One difference between the forms.** The rules on underscores and `lambda` are checked for
functions. In the expression form they are not checked yet: there an expression is only compiled and
its free names checked. The examples use neither.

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

## Where to go next

* [The guide](writing-a-system.md): the same parts with their reasons and with longer examples.
* [The glossary](glossary.md): the terms of the papers (Axiom 0, horizon, Pending, τ_root, R2).
* [`docs/schema/`](schema): the grammars of Layers 2 and 3 as JSON Schema, for editors and tools.
