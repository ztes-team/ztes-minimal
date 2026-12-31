# The passage of examples/passage/snapshot with a merge that names its reads

*Written by [`generate.py`](../generate.py) for study [X32](../../DESIGN.md).*

Four members report presence, a merge records who is present by the latest reports, and a passage needs a complete round. In
[`examples/passage/snapshot`](../../../../examples/passage/snapshot/DESIGN.md) the criterion of the merge compares the round with the latest
reports at the moment of the judgment. Here a round also states, in `seen`, how many reports of each member it has read, and the
criterion judges the round on those reports. Its judgment therefore stays true when further reports arrive, and it replays on every copy.
