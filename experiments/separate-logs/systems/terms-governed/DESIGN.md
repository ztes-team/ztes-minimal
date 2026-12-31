# Terms as governance: a new version of the criterion

*Written by [`generate.py`](../generate.py) for study [X33](../../DESIGN.md).*

The terms of a payment change once. Terms 1 need the consent of the first party. Terms 2 also need the consent of the second
party as its last entry; that party first consents and then objects. The change is a new version of the criterion, carried by an event of
`governor`. Each version declares only the streams that its rule reads (§4.2.7).
