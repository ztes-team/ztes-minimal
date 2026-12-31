# An account whose worker is replaced while it may still write

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

The successor `account_2` has its own lineage (Corollary 13). It records the number of entries it has seen from
`account_1` and selects a request only if that number is zero. If both accounts select the same request, only
one withdrawal follows. The rule issues a refund exactly when both distinct withdrawals `p` and `q` are recorded.
It reverses the one that `account_1` did not select. Equal recorded choices and withdrawals give the same
compensation. Different deliveries may change those choices.
