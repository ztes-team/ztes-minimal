# grammar: the constructs of the language reference that no example uses

`docs/language.md` allows some constructs that none of the examples needs. This system uses each
of them once, so that `tests/test_language.py` runs them and the grammar agrees with what is
executed:

| Construct | Where |
|---|---|
| `select: "first"` | `start`: the first tick, times ten |
| `select: "exists"` with a `where` | `flags`: whether a tick 3 is recorded |
| annotated assignment | `flags/ontology.v1.py`: `total: Fraction = Fraction(0)` |
| `for … else` | `flags/ontology.v1.py`: the `else` adds 100 when no tick exceeds 9 |
| `:=` | `flags/ontology.v1.py`: the number of ticks, named inside an expression |

`tick` admits 1 to 5. `start` waits for the first tick and admits 10. `flags` waits for five ticks
and admits the sum 1 + … + 5 + 100 = 115, that tick 3 exists, and that there are five ticks.

## Expected end

14 events: the genesis, six specifications and seven admissions (`tick` 1–5, `start` 10, `flags`
once). Every
abstraction ends waiting, because its own lineage is in its horizon and nothing further is due.
