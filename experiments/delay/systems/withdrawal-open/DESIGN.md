# Two withdrawals from one account, each naming what it has read

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

The same rule as in [`withdrawal-latest`](../withdrawal-latest/DESIGN.md), but a withdrawal states in `seen` how many
withdrawals of the other it has read, and the criterion judges that number. The judgment stays true when the
other withdrawal arrives. If both record zero, both orders pass the criterion checks. On the second
prefix, however, a fresh realization would report one. The system has no joint balance constraint.
