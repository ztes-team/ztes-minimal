# The account kept by compensation

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

Specification (3) of the account. The withdrawals are those of [`withdrawal-open`](../withdrawal-open/DESIGN.md), and
nobody waits. `refund` states the rule of the account: once both withdrawals are recorded, the one of `q` is
compensated. For fixed withdrawals the rule gives the same compensation under every delay. Some schedules
admit only one withdrawal and no refund. The record shows any temporary breach and its repair (§9.3).
