"""examples/gpu-tour/tsplib.py: the parser, TSPLIB's metric on its two code paths, the judge and the
renumbering that the GPU calls use. The checks against tsplib95 and TSPLIB's optimal tours need the
TSPLIB files and are recorded in examples/gpu-tour/DESIGN.md; these tests need nothing."""
import random
import sys

import pytest

from conftest import ROOT

sys.path.insert(0, str(ROOT / "examples" / "gpu-tour"))
import tsplib  # noqa: E402

SMALL = """NAME : tiny5
COMMENT : real coordinates, as in u1817
TYPE : TSP
DIMENSION : 5
EDGE_WEIGHT_TYPE : EUC_2D
NODE_COORD_SECTION
1 0.0 0.0
2 2.5 0
3 2.5 1.5e0
4 -0.25 1.5
5 1.0 0.75
EOF
"""


def test_parse_reads_real_coordinates_and_header():
    p = tsplib.parse(SMALL)
    assert (p["name"], p["kind"], p["n"]) == ("tiny5", "EUC_2D", 5)
    assert p["xy"][2] == (2.5, 1.5) and p["xy"][3] == (-0.25, 1.5)


@pytest.mark.parametrize("bad, why", [
    (SMALL.replace("EUC_2D", "ATT"), "not supported"),
    (SMALL.replace("TYPE : TSP", "TYPE : ATSP"), "not a symmetric"),
    (SMALL.replace("3 2.5 1.5e0", "4 2.5 1.5"), "where 3 was expected"),
    (SMALL.replace("DIMENSION : 5", "DIMENSION : 6"), "for dimension 6"),
    (SMALL.replace("NODE_COORD_SECTION", "EDGE_WEIGHT_SECTION"), "not supported"),
])
def test_parse_refuses_what_it_does_not_read(bad, why):
    with pytest.raises(ValueError, match=why):
        tsplib.parse(bad)


def test_nint_rounds_halves_up_and_ceil_rounds_up():
    assert tsplib.dist((0, 0), (2.5, 0), "EUC_2D") == 3          # TSPLIB's nint, not Python's round (2)
    assert tsplib.dist((0, 0), (0.5, 0), "EUC_2D") == 1
    assert tsplib.dist((0, 0), (2.4, 0), "EUC_2D") == 2
    assert tsplib.dist((0, 0), (2.1, 0), "CEIL_2D") == 3
    assert tsplib.dist((0, 0), (3, 4), "EUC_2D") == 5


@pytest.mark.parametrize("kind", tsplib.KINDS)
def test_matrix_and_judge_agree_on_random_instances(kind):
    pytest.importorskip("numpy")
    rng = random.Random(7)
    xy = [(rng.uniform(0, 1000), rng.uniform(0, 1000)) for _ in range(60)] + [(10.5, 0), (13.0, 0)]
    M = tsplib.matrix(xy, kind, block=7)                  # blocks that do not divide n
    assert all(M[i][j] == tsplib.dist(xy[i], xy[j], kind) for i in range(len(xy)) for j in range(len(xy)))
    tour = list(range(len(xy)))
    rng.shuffle(tour)
    assert tsplib.length(xy, tour, kind) == sum(int(M[tour[i - 1]][tour[i]]) for i in range(len(tour)))


def test_judge_refuses_a_tour_that_is_not_a_permutation():
    xy = tsplib.parse(SMALL)["xy"]
    assert tsplib.judge([0, 1, 2, 3, 4], xy, "EUC_2D")[0]
    assert tsplib.judge([0, 1, 2, 3], xy, "EUC_2D")[2] == "4 cities for 5"
    assert "not a permutation" in tsplib.judge([0, 1, 2, 3, 3], xy, "EUC_2D")[2]


def test_renumbering_keeps_city_zero_and_maps_back():
    n = 9
    for perm in (0, 1, 5):
        order = tsplib.relabel(n, perm)
        assert order[0] == 0 and sorted(order) == list(range(n))
        route = [0, 3, 3, 1, 8, 2, 7, 4, 6, 5, 0]           # cuOpt's route in new labels, a repeat included
        tour = tsplib.tour_from_route(route, order)
        assert tour == [order[j] for j in [0, 3, 1, 8, 2, 7, 4, 6, 5]]
    assert tsplib.relabel(n, 1) != tsplib.relabel(n, 2)


def test_parse_tour_and_sha_ignore_line_ends():
    assert tsplib.parse_tour("NAME : x\nTYPE : TOUR\nTOUR_SECTION\n1\n3 2\n-1\nEOF\n") == [0, 2, 1]
    assert tsplib.sha256(SMALL) == tsplib.sha256(SMALL.replace("\n", "\r\n"))


def test_ladder_is_sorted_and_checked():
    sizes = [v[0] for v in tsplib.LADDER.values()]
    assert sizes == sorted(sizes) and all(len(v[2]) == 64 for v in tsplib.LADDER.values())


def test_nearest_neighbour_is_a_tour_and_greedy():
    xy = [(0, 0), (10, 0), (1, 0), (2, 0), (9, 0)]
    t = tsplib.nearest_neighbour(xy, "EUC_2D")
    assert t == [0, 2, 3, 4, 1] and tsplib.judge(t, xy, "EUC_2D")[0]


def test_decomposition_joins_open_paths_into_one_tour():
    import decompose
    rng = random.Random(3)
    xy = [(rng.uniform(0, 100), rng.uniform(0, 100)) for _ in range(203)]
    for k in (2, 4, 8):
        parts = decompose.order(decompose.split(range(len(xy)), xy, k), xy)
        assert sorted(c for p in parts for c in p) == list(range(len(xy)))
        assert max(map(len, parts)) - min(map(len, parts)) <= 1
        sm = decompose.seams(parts, xy, "EUC_2D")
        paths = []
        for part, (e, x) in zip(parts, sm):
            assert e != x and e in part and x in part
            path = [e] + [c for c in part if c not in (e, x)] + [x]
            assert decompose.path_ok(path, part, e, x) and not decompose.path_ok(path[::-1], part, e, x)
            paths.append(path)
        tour = decompose.join(paths)
        ok, length, _ = tsplib.judge(tour, xy, "EUC_2D")
        inner = sum(decompose.path_length(xy, p, "EUC_2D") for p in paths)
        seam = sum(tsplib.dist(xy[paths[i][-1]], xy[paths[(i + 1) % k][0]], "EUC_2D") for i in range(k))
        assert ok and length == inner + seam


def test_open_path_route_maps_back():
    order = tsplib.shuffled(6, 4)
    assert sorted(order) == list(range(6)) and tsplib.shuffled(6, 0) == list(range(6))
    assert tsplib.path_from_route([2, 2, 0, 5, 1, 4, 3], order) == [order[j] for j in [2, 0, 5, 1, 4, 3]]


def test_windows_cover_the_tour_and_keep_their_ends():
    import decompose
    tour = list(range(103))
    random.Random(5).shuffle(tour)
    for off in (0, 13, 103 + 7):
        rotated, spans = decompose.windows(tour, 8, off)
        assert sorted(rotated) == sorted(tour) and spans[0][0] == 0 and spans[-1][1] == len(tour)
        assert all(b > a for a, b in spans) and all(spans[i][1] == spans[i + 1][0] for i in range(7))
        n, o = len(tour), off % len(tour)
        assert rotated[n - o:] + rotated[:n - o] == tour            # the rotation undone, as tsplib_windows does
