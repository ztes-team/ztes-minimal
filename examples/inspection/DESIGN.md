# Two inspection reports for one item

This example applies the **functional factorization** of §4.3.4 and Lemma 6
to maps on histories. The [earlier example](../factorization/DESIGN.md)
concerns integer factorization. Both use the ordinary admission rule.

## 1. Problem

Two inspectors submit revised reports on one item. A report gives a grade in {1, 2}
and a clearance bit. The item receives the lower current grade only if both inspectors
clear it. A negative clearance is itself a report that can be admitted. It can
prevent a release. The first admitted release closes this particular task.

## 2. Relations and domain assumptions

The two streams preserve their own orders. A later report supersedes an earlier
one for a future attempt. Earlier judgments retain their original prefixes.
Fix an item u and the source relation R = {(u, 1), (u, 2)}. Interpret an
admitted release carrying grade w as (u, w). This interpretation records
the outcome for the item. Justifying it requires the relevant prefix.
Fix the specifications, the registration prefix (genesis and six
registrations) and the invocation parameters for a first release attempt.
A cut (i, j) gives the lengths of the two report prefixes. Allow every
interleaving that preserves each stream's order.

| Local position | left | right |
|---|---|---|
| 1 | 2, clear | 1, clear |
| 2 | 2, withheld | 2, withheld |
| 3 | 1, clear | 2, clear |

A prefix with both reports available determines the pair (m, q), where m is
the lesser of the latest grades and q is the conjunction of their clearances.
Write ⊥ if either report is missing. Grade zero is reserved as a local
sentinel and is never an admitted grade.

## 3. Abstractions and projection

- `left` and `right` propose the next report in their fixed series. Each criterion
  checks the series, position and grade.
- `release` proposes grade m once both reports are present. For any submitted
  grade w the criterion checks q and w = m. In the missing case the realization
  has no output and the criterion, evaluated separately on a supplied grade,
  is false. The execution rule makes no call to the criterion on a pending attempt.
- The count k in the specifications counts prior **admitted** releases.
  It remains zero after a pending or rejected attempt. After a release the
  realization is undefined and the criterion rejects any supplied grade.

## 4. The coarsest sufficient partition

Write π for ⊥ or (m, q). Consider the joint task of determining the partial
realization, including undefinedness, and the criterion for every supplied
grade. The formulas above compute both from π. Conversely, undefinedness
identifies ⊥. Otherwise the proposed grade recovers m and the criterion at
that grade recovers q. Every sufficient view must therefore separate any
two distinct values of π. Each value occurs, as the table shows.

| π | Witness cut | Cuts | Ordered prefixes |
|---|---|---:|---:|
| ⊥ | (0, 0) | 7 | 7 |
| (1, false) | (2, 1) | 2 | 13 |
| (1, true) | (1, 1) | 3 | 26 |
| (2, false) | (1, 2) | 3 | 19 |
| (2, true) | (1, 3) | 1 | 4 |

The five classes are specific to the joint task. The realization alone
has three possible answers. The criterion alone has three response
functions, accepting either no grades, grade 1 alone or grade 2 alone.
At a single fixed grade in {1, 2} only two Boolean answers occur.
The execution status has three values. Retaining the admitted grade as
well gives four classes. These counts measure distinguishable outcomes.
Communication costs require a separate model.

## 5. Limits of the view

At cuts (1, 1) and (2, 1) the proposed grade agrees and the judgments differ.
At (1, 1) and (3, 1) the projected values coincide, although the latest
left reports have different local ordinals. A stream name and a local
ordinal locate a report within a fixed record. Even at cut (1, 1), the
left and right reports occupy global positions 7 and 8 in one order and
8 and 7 in the other. The report content alone cannot identify an occurrence.

Extending (1, 1) to (1, 3) before the attempt changes the proposed grade
from 1 to 2. Both pairs in R are attainable. The input stability hypothesis
of Theorem W fails. The [study of rule changes](../../experiments/inspection-evolution/README.md)
examines how the required information varies with the criterion.

## Expected end

The default plan admits grade 1 at (1, 1), completes both report series
and passes replay with 14 entries. The `any_schedule` expectations apply
to runs continued to a terminal prefix. Both series must be complete there,
as any remaining report is admissible. At cut (3, 3) both reports clear
the item, so a release is still possible unless one was already admitted.
Every terminal record therefore contains exactly one release. Replay
checks its grade against the prefix at admission.

[The tests](../../tests/test_inspection.py) also compare two finite
families with **one** attempt. Each cut contributes as many ordered prefixes
as there are ways to choose i left positions among i + j. The 69 prefixes
give 7 pending attempts, 32 rejections and 30 admissions. Inserting one
attempt into each of seven slots in each of the 20 complete report orders
gives 140 schedules. These yield 50 pending attempts, 50 rejections and
40 admissions (36 of grade 1 and 4 of grade 2). A prefix can have multiple
continuations, which accounts for the different multiplicities.
