# An account whose worker is replaced while it may still write

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

A worker is replaced without any agreement (Corollary 13). `account_2` takes over from `account_1`, and nobody establishes whether `account_1`
has really stopped. Each account writes a stream of its own, so no address is written by both. `account_2` states in `seen` how many
entries of `account_1` it has read, and enters a request only if it has read none. If `account_1` was only late, both may have entered a request
and both withdrawals may be admitted. `refund` waits for that fact and compensates the withdrawal that `account_1` has not entered. The
rule is fixed and the events are recorded, so every delay leaves the same compensation.
