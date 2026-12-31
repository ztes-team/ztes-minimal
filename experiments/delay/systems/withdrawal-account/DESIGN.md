# The account as an abstraction: its stream orders the requests

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

Specification (1) of the account. The resource is the abstraction `account`, and its state is its stream: the
requests in the order in which it has entered them. A withdrawal is admitted when its request is among the first
HOLDS entries. Which request comes first depends on what reaches `account` first; it is a fact of the record from
then on, and every later delay leaves it as it is.

`account` is the only abstraction whose next event is not determined by its inputs, so it has one writer.
