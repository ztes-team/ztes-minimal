"""TSPLIB symmetric instances for the GPU: a small parser, the TSPLIB metric and the judge of a tour.

The library tsplib95 is not used: it builds a matrix by one Python call per pair (7.8 s for d2103
here, so about five minutes for usa13509), its node numbering is not the same for all files (its
issue 23), and version 0.7.1 installs only beside NetworkX 2 (its issue 26). What is used instead, and why it can be trusted:

  * parse() reads the header and NODE_COORD_SECTION, with coordinates as real numbers (u1817, d2103
    and usa13509 have non-integral ones) and node ids that must be 1..n in order;
  * the metric is TSPLIB's: EUC_2D is nint(sqrt(dx*dx + dy*dy)) with nint(x) = floor(x + 0.5),
    CEIL_2D the ceiling, both in float64 (float32 can move a value across a .5 boundary);
  * matrix() computes it by blocks with numpy (on the GPU side), length() edge by edge in plain
    Python (on the caller's side): two code paths for one definition, and both agree with tsplib95
    and give the published optimum on TSPLIB's optimal tours (DESIGN.md, "TSPLIB").

The optimum of each instance of the ladder is TSPLIB's and DIMACS's (Challenge page "opts"); the
SHA-256 of each file is that of the copy checked here, so a different copy is refused.
"""
import hashlib
import math

KINDS = ("EUC_2D", "CEIL_2D")

LADDER = {   # name: (cities, optimum, sha256 of the .tsp file)
    "kroA200": (200, 29368, "fd1f7640e823286826796bfccd103787c25f0b52e7275fae7eabf286303c0cbe"),
    "pr439": (439, 107217, "45118258cc9f42372f3eed76bcbc9a99902052b508ccdf65e5c5469398f1b2fa"),
    "rat783": (783, 8806, "b9535dc5e44549f613bf6e34ee8667eed6f7a13e6b74c0b0451de95a480cabde"),
    "pr1002": (1002, 259045, "2211b491e3b8c6ad087d58ead2a8480f9b1bb006fc4b9a245fc594cedd2ee8a7"),
    "u1817": (1817, 57201, "a91126f8908ae999bd9358ad43bf4b88c7298cdef19c67acbfe9b6819d1d56b0"),
    "pcb3038": (3038, 137694, "25081ac540357ec34935a4b366f32e58b0d605565b888f876211769ec972b87a"),
    "fnl4461": (4461, 182566, "bf07fbb812efbb179e573ee419b40979cd7dc56daafce0d4ee4eebcd55804241"),
    "rl5915": (5915, 565530, "f0a3d2f8ea18e53b1428bab2ad5dd976b887101063371aae092a2ead20eaa899"),
    "usa13509": (13509, 19982859, "f2d7c9f97b9b343b868c72388241e803f099af551e563a10e183778b7e38ada1"),
}
CHECK_TOURS = {"pcb442": 50778, "pr1002": 259045, "pr2392": 378032}   # TSPLIB ships their optimal tours


def sha256(text):
    """Of the text with Unix line ends, so a copy saved on Windows checks the same."""
    return hashlib.sha256(text.replace("\r\n", "\n").encode("utf8")).hexdigest()


def parse(text):
    """{"name", "kind", "n", "xy"}: xy a list of (x, y) floats, city i is TSPLIB node i + 1."""
    head, xy, section = {}, [], None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line == "EOF":
            break
        if section == "NODE_COORD_SECTION" and line[0] in "+-.0123456789":
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"short coordinate line: {line[:60]}")
            if int(parts[0]) != len(xy) + 1:
                raise ValueError(f"node {parts[0]} where {len(xy) + 1} was expected")
            xy.append((float(parts[1]), float(parts[2])))
            continue
        if ":" in line:
            key, _, value = line.partition(":")
            head[key.strip().upper()] = value.strip()
            section = None
        else:
            section = line.upper()
            if section != "NODE_COORD_SECTION":
                raise ValueError(f"section {section} is not supported (only coordinates)")
    if head.get("TYPE", "TSP").split()[0] != "TSP":
        raise ValueError(f"type {head.get('TYPE')} is not a symmetric TSP")
    kind = head.get("EDGE_WEIGHT_TYPE", "")
    if kind not in KINDS:
        raise ValueError(f"edge weight type {kind or '(none)'} is not supported: {KINDS}")
    n = int(head["DIMENSION"])
    if len(xy) != n:
        raise ValueError(f"{len(xy)} coordinates for dimension {n}")
    return {"name": head.get("NAME", "").split()[0] if head.get("NAME") else "", "kind": kind, "n": n, "xy": xy}


def parse_tour(text):
    """The node sequence of a TSPLIB .tour file, as cities 0..n-1."""
    out, inside = [], False
    for raw in text.splitlines():
        line = raw.strip()
        if line == "TOUR_SECTION":
            inside = True
            continue
        if inside:
            for tok in line.split():
                if tok in ("-1", "EOF"):
                    return out
                out.append(int(tok) - 1)
    return out


def dist(a, b, kind):
    d = math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2)
    return math.ceil(d) if kind == "CEIL_2D" else math.floor(d + 0.5)


def length(xy, tour, kind):
    """The closed tour's length, edge by edge (the judge's own computation, no matrix)."""
    return sum(dist(xy[tour[i - 1]], xy[tour[i]], kind) for i in range(len(tour)))


def judge(tour, xy, kind):
    """(ok, length, why): ok when the tour visits every city exactly once."""
    n = len(xy)
    if len(tour) != n:
        return False, -1, f"{len(tour)} cities for {n}"
    if sorted(tour) != list(range(n)):
        missing = n - len(set(t for t in tour if 0 <= t < n))
        return False, -1, f"not a permutation ({missing} cities missing)"
    return True, length(xy, tour, kind), ""


def matrix(xy, kind, block=512):
    """The full integer matrix by numpy, by blocks of rows in float64; int32 (exact as float32 up to 2**24)."""
    import numpy as np
    P = np.asarray(xy, dtype=np.float64)
    n = len(P)
    M = np.empty((n, n), dtype=np.int32)
    for s in range(0, n, block):
        d = np.sqrt(((P[s:s + block, None, :] - P[None, :, :]) ** 2).sum(axis=2))
        M[s:s + block] = np.ceil(d) if kind == "CEIL_2D" else np.floor(d + 0.5)
    return M


def relabel(n, perm):
    """The same problem with its cities numbered anew, city 0 kept first: new label j is old city order[j]."""
    import random
    if not perm:
        return list(range(n))
    rest = list(range(1, n))
    random.Random(perm).shuffle(rest)
    return [0] + rest


def tour_from_route(locations, order):
    """cuOpt's route (labels of the renumbered problem, from 0 back to 0) as a tour of the original cities."""
    walk = []
    for x in locations:
        x = int(x)
        if not walk or walk[-1] != x:                  # a location repeated in a row is one visit
            walk.append(x)
    if len(walk) > 1 and walk[-1] == walk[0]:
        walk = walk[:-1]
    return [order[j] for j in walk]


def nearest_neighbour(xy, kind, start=0):
    """The nearest-neighbour tour from start: a cheap reference (usually some 20-25 % above the optimum)."""
    n = len(xy)
    left = set(range(n)) - {start}
    tour = [start]
    while left:
        here = xy[tour[-1]]
        nxt = min(left, key=lambda c: (dist(here, xy[c], kind), c))
        left.remove(nxt)
        tour.append(nxt)
    return tour


def path_from_route(locations, order):
    """cuOpt's route of an open path (labels of the renumbered part) as a path of the part's own cities."""
    walk = []
    for x in locations:
        x = int(x)
        if not walk or walk[-1] != x:
            walk.append(x)
    return [order[j] for j in walk]


def shuffled(n, perm):
    """A renumbering of all n locations (an open path has no city that must stay first)."""
    import random
    order = list(range(n))
    if perm:
        random.Random(perm).shuffle(order)
    return order
