# The account by a rule over recorded claims, one of which never comes

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

Specification (2) of the account. The contenders are known. Each records one entry, a claim or a pass, and each
withdrawal waits for both entries and applies the same rule to them: the first HOLDS claims in the order p, q. The
decision is determined by its inputs, so it needs neither an order of arrival nor a single writer. Its price is
the wait for the slower entry: if one contender never answers, the other stays Pending and nothing wrong is admitted.
