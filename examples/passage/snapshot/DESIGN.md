# passage-snapshot

One of the three systems of the synchronized-passage study (`experiments/passage`, DESIGN.md there).
Four members report presence; a report is one draw below 10 from the member's own random source and
counts as present when it is below P = 7. Each member makes at most K = 12 reports. The passage
abstraction admits one passage.


- **snapshot**: a merge records, after each new report, the members whose latest report is present (a round). The passage passes at the first complete round the merge has recorded.

