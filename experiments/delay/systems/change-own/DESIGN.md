# The same change of versions, carried by an event of the own stream

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

The system of [`change-foreign`](../change-foreign/DESIGN.md) with one difference: an authority only states that a change is
due, and `a` and `b` carry their own next version, in an event of their own stream, once they have read the statement. The place of
the change among the events of `a` is then a fact of the stream of `a`, and every order that keeps the reads is Valid.
