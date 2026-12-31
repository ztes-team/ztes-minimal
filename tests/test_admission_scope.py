"""Finite checks for §§5.7 and 6.9, independent of the X32 and X33 drivers.

The models below test implications and their hypotheses on small domains.
They neither implement Z0 nor establish the general results by enumeration.
"""
from collections import Counter
from itertools import combinations, permutations, product


def _extends(order, edges):
    return all(order.index(a) < order.index(b) for a, b in edges)


def test_w_agreement_at_one_address():
    """W(a) with a fixed own prefix and version, and two one-entry input streams."""
    inputs = list(product((0, 1), repeat=2))
    extensions = [(x, y) for x, y in product(inputs, repeat=2)
                  if x[0] <= y[0] and x[1] <= y[1]]
    total = stable = 0
    for values in product((None, 0, 1), repeat=len(inputs)):
        total += 1
        g = dict(zip(inputs, values))  # None denotes an undefined proposal.
        if all(g[x] is None or g[x] == g[y] for x, y in extensions):
            stable += 1
            assert len(set(values) - {None}) <= 1
    assert (total, stable) == (81, 11)


def _writes(first, second, evidence=False):
    """Every record that two workers of one lineage can write at the addresses 1 and 2, over all schedules.

    A foreign stream has two entries. A worker holds a prefix of it, of length x, and the entries of its own
    lineage that it wrote or received. first[x] and second[y][x] give the next content or None, where y is the
    first entry of the lineage. A worker writes without a test whether the address is taken. With `evidence`
    the record also holds x.
    """
    start = ((0, ()), (0, ()))
    seen, todo, written = {start}, [start], {1: set(), 2: set()}
    while todo:
        state = todo.pop()
        for w in (0, 1):
            (x, own), (_, other) = state[w], state[1 - w]
            steps = [(x + 1, own)] if x < 2 else []
            if len(own) < len(other):
                steps.append((x, own + (other[len(own)],)))              # the next record of the other worker
            if len(own) < 2:
                content = (second[own[0]] if own else first)[x]
                if content is not None:
                    written[len(own) + 1].add((content, x) if evidence else content)
                    steps.append((x, own + (content,)))
            for mine in steps:
                new = (mine, state[1]) if w == 0 else (state[0], mine)
                if new not in seen:
                    seen.add(new)
                    todo.append(new)
    return written


def test_corollary_15_a_plain_write_suffices_for_stable_maps():
    """Two workers of one determinate lineage never test an address, and each address gets one record."""
    tables = list(product((None, 0, 1), repeat=3))
    stable = [t for t in tables if all(a is None or a == b for a, b in zip(t, t[1:]))]
    assert len(stable) == 7
    two_with_evidence = 0
    for first, *second in product(stable, repeat=3):
        assert all(len(records) <= 1 for records in _writes(first, second).values())
        two_with_evidence += any(len(records) > 1 for records in _writes(first, second, evidence=True).values())
    assert two_with_evidence > 0                                         # the reads must stay outside the record
    # Without stability the first address gets two records exactly if the map takes two values.
    nothing = [(None,) * 3] * 2
    conflicts = [t for t in tables if len(_writes(t, nothing)[1]) > 1]
    assert conflicts == [t for t in tables if {0, 1} <= set(t)] and len(conflicts) == 12


def test_counterexample_7_has_no_order_preserving_both_versions():
    """Enumerate orders of four events, independently of worker schedules."""
    reads = [('g2', 'a'), ('g1', 'b')]
    versions = [('a', 'g1'), ('b', 'g2')]
    orders = list(permutations(('g1', 'g2', 'a', 'b')))
    readable = [p for p in orders if _extends(p, reads)]
    assert (len(orders), len(readable)) == (24, 6)
    assert not any(_extends(p, versions) for p in readable)


def _subsets(events):
    for size in range(len(events) + 1):
        for subset in combinations(sorted(events), size):
            yield frozenset(subset)


def _objections(others, reads, judgment):
    """Derive individual objections from a table indexed by eligible copies."""
    objections = set()
    for x in others - reads:
        outcomes = [ok for copy, ok in judgment.items() if x in copy]
        if outcomes and not any(outcomes):
            objections.add(x)
    return objections


def _judgments(others, reads):
    """Each event passes on its direct reads. All larger eligible copies vary freely."""
    larger = [copy for copy in _subsets(others) if reads < copy]
    for bits in product((False, True), repeat=len(larger)):
        judgment = dict(zip(larger, bits))
        judgment[reads] = True
        yield judgment


def test_lemma_12_all_judgments_on_three_single_event_streams():
    """Here versions are fixed and unrelated entries cannot change the constructor."""
    events = range(3)
    others = [set(events) - {e} for e in events]
    orders = list(permutations(events))
    before = {p: [frozenset(p[:p.index(e)]) for e in events] for p in orders}
    counts = Counter()
    for reads in product(*map(_subsets, others)):
        read_edges = {(x, e) for e in events for x in reads[e]}
        readable = [p for p in orders if _extends(p, read_edges)]
        if not readable:
            continue
        counts['acyclic reads'] += 1
        tables = [_judgments(others[e], reads[e]) for e in events]
        for judgments in product(*tables):
            counts['instances'] += 1
            valid = {p for p in readable if all(judgments[e][before[p][e]] for e in events)}
            objections = [_objections(others[e], reads[e], judgments[e]) for e in events]
            edges = read_edges | {(e, x) for e in events for x in objections[e]}
            linear = {p for p in orders if _extends(p, edges)}

            assert valid <= linear  # Lemma 12(i)
            joint = all(ok for e in events for copy, ok in judgments[e].items()
                        if copy.isdisjoint(objections[e]))
            if joint:
                assert valid == linear  # Lemma 12(ii)
                counts['joint'] += 1
                if linear:
                    counts['joint and acyclic'] += 1
            if linear - valid:
                counts['bad extension'] += 1
                if not valid:
                    counts['no valid extension'] += 1

    assert counts == {
        'acyclic reads': 25, 'instances': 1856, 'joint': 496, 'joint and acyclic': 289,
        'bad extension': 664, 'no valid extension': 146,
    }


def test_lemma_12_version_only_objection():
    """Outside W3, g can change the applicable version even if both criteria accept."""
    def record(copy):
        return ('i', int('g' in copy), 7)

    def criterion(version, content):
        return version in (0, 1) and content == 7

    reads = frozenset()
    event = record(reads)
    judgment = {}
    for copy in _subsets({'g'}):
        current = record(copy)
        accepted = criterion(current[1], event[2])
        assert accepted
        judgment[copy] = current == event and accepted
    assert judgment[reads]
    assert _objections({'g'}, reads, judgment) == {'g'}


def test_corollary_12_adjacent_checks():
    """Certify a proposed cut in a complete stream with the target excluded.

    Necessity here concerns exact positions with all cuts possible and no
    information except comparisons of individual entries with the target.
    """
    pairs = interiors = 0
    for n in range(17):
        for j in range(n + 1):
            for actual in range(n + 1):
                pairs += 1
                left = j == 0 or j <= actual
                right = j == n or actual < j + 1
                assert (left and right) == (actual == j)
            if 0 < j < n:
                interiors += 1
                for neighbor, required in ((j - 1, j), (j + 1, j + 1)):
                    changed = [i for i in range(1, n + 1) if (i <= neighbor) != (i <= j)]
                    assert changed == [required]
    assert (pairs, interiors) == (1785, 120)
