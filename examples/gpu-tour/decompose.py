"""A large tour from parts below cuOpt's size threshold: split the cities, order the parts, choose the
seams, and join the open paths that come back into one closed tour (the judge then checks it whole).

split: recursive median bisection along the longer side (balanced, spatially compact parts).
order: the cyclic order of the parts that minimises the tour of their centroids (exact, k <= 9).
seams: between consecutive parts the closest pair of cities, an exit of one part and the entry of the
next; a part's entry and exit are different cities.
"""
import itertools
import math

import tsplib


def split(cities, xy, k):
    """k parts (k a power of two) of the given cities."""
    if k == 1:
        return [list(cities)]
    xs = [xy[c][0] for c in cities]
    ys = [xy[c][1] for c in cities]
    axis = 0 if max(xs) - min(xs) >= max(ys) - min(ys) else 1
    s = sorted(cities, key=lambda c: (xy[c][axis], xy[c][1 - axis], c))
    h = len(s) // 2
    return split(s[:h], xy, k // 2) + split(s[h:], xy, k // 2)


def order(parts, xy):
    """The parts in the cyclic order of the shortest tour through their centroids (part 0 first)."""
    cen = [(sum(xy[c][0] for c in p) / len(p), sum(xy[c][1] for c in p) / len(p)) for p in parts]
    d = lambda a, b: math.dist(cen[a], cen[b])
    best = min(itertools.permutations(range(1, len(parts))),
               key=lambda t: sum(d(a, b) for a, b in zip((0,) + t, t + (0,))))
    return [parts[i] for i in (0,) + best]


def _closest(A, B, xy, kind, not_a=(), not_b=()):
    best = None
    for a in A:
        if a in not_a:
            continue
        pa = xy[a]
        for b in B:
            if b in not_b:
                continue
            v = tsplib.dist(pa, xy[b], kind)
            if best is None or v < best[0]:
                best = (v, a, b)
    return best[1], best[2]


def seams(parts, xy, kind):
    """[(entry, exit)] per part, in the given cyclic order."""
    k = len(parts)
    entry, exit_ = [None] * k, [None] * k
    for i in range(k):
        j = (i + 1) % k
        not_a = {entry[i]} if entry[i] is not None else set()
        not_b = {exit_[j]} if exit_[j] is not None else set()
        exit_[i], entry[j] = _closest(parts[i], parts[j], xy, kind, not_a, not_b)
    return list(zip(entry, exit_))


def path_ok(path, part, entry, exit_):
    return (len(path) == len(part) and path[:1] == [entry] and path[-1:] == [exit_]
            and set(path) == set(part))


def path_length(xy, path, kind):
    return sum(tsplib.dist(xy[path[i - 1]], xy[path[i]], kind) for i in range(1, len(path)))


def join(paths):
    """The closed tour: the paths one after another (each from its entry to its exit)."""
    return [c for p in paths for c in p]


def windows(tour, k, offset):
    """The tour rotated by offset and cut into k consecutive stretches: (rotated, [(a, b)]) with the
    stretch rotated[a:b]. A stretch keeps its first and last city; whatever path between them is put
    back, the tour stays a tour and changes in length exactly by the change of the stretch."""
    n = len(tour)
    offset %= n
    rotated = tour[offset:] + tour[:offset]
    bounds = [round(i * n / k) for i in range(k + 1)]
    return rotated, list(zip(bounds[:-1], bounds[1:]))
