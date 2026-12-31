# Two withdrawals from one account, each judged on the latest state

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

The account holds 1. `p` and `q` each want to withdraw 1, and each is admitted when no withdrawal of the other
is in the record. The judgment reads the state of the record as it is when the event is judged. Over one record
exactly one of them is admitted. On two copies that have not met both can be.
