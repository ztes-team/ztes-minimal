# A change of versions carried by an event of another stream

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

`authority_1` carries version 2 of the criterion of `a`, and `authority_2` that of `b`. Version 1 of `a` admits an act
after an event of `authority_2`, version 1 of `b` after an event of `authority_1`; version 2 of each admits nothing.

Condition (W3) of Theorem W fails, since the versions of `a` change by an event of another stream. A copy on which `a` acts
may hold the change of `b` and not its own, and the copy of `b` the reverse. Then the act of `a` belongs before `authority_1`,
that before the act of `b`, that before `authority_2` and that before the act of `a` (Counterexample 7).
