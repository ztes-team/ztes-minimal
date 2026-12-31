# The account kept by compensation

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

Specification (3) of the account. The withdrawals are those of [`withdrawal-open`](../withdrawal-open/DESIGN.md), and
nobody waits. `refund` states the rule of the account: once both withdrawals are recorded, the one of `q` is
compensated. That both are recorded is a positive fact, and the rule is fixed, so the compensation is the same under
every delay. The rule of the account can be broken for a time, and the record shows both the breach and the repair (§9.3).
