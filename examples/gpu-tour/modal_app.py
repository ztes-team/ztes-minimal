"""NVIDIA cuOpt on a Modal GPU: the service that examples/gpu-tour calls (step 0: a probe).

The app is run from probe.py (`app.run()`, nothing stays deployed). The image installs cuOpt from
NVIDIA's package index; the function solves a tour with time windows from city 0 by cuOpt's routing
solver: one vehicle, every other city an order with its window, and, when cuOpt accepts them, each
precedence pair [p, q] as a pickup at p and a delivery at q. Whatever cuOpt returns is only a
proposal: the caller judges it again against the windows and the pairs.
"""
import time

import modal

app = modal.App("ztes-gpu")
image = (modal.Image.debian_slim(python_version="3.12")
         .pip_install("cuopt-cu12==26.10.*", "nvidia-cuda-runtime-cu12==12.9.*",
                      extra_index_url="https://pypi.nvidia.com"))


def _solve(D, A, B, PAIRS, time_limit, pairs, windows=True):
    """One tour by cuOpt. With pairs, every order is a pickup and delivery pair, as cuOpt requires:
    a precedence pair [p, q] is a pickup at p and a delivery at q, and every other city c is a
    pickup and a delivery both at c (cost 0 between them). Without pairs, every city is one order
    and the precedence is left to the caller's check."""
    import cudf
    import numpy as np
    from cuopt import routing
    n = len(D)
    if pairs and PAIRS:
        firsts = [p for p, _ in PAIRS] + [q for _, q in PAIRS]
        if len(set(firsts)) != len(firsts) or 0 in firsts:
            raise ValueError("a city in more than one pair, or the depot in a pair")
        free = [c for c in range(1, n) if c not in firsts]
        pick = [p for p, _ in PAIRS] + free
        drop = [q for _, q in PAIRS] + free
        locs = pick + drop
    else:
        locs = list(range(1, n))
    dm = routing.DataModel(n, 1, len(locs))
    M = cudf.DataFrame(np.array(D, dtype=np.float32))
    dm.add_cost_matrix(M)
    try:
        dm.add_transit_time_matrix(M)
    except Exception:                       # older releases take the cost matrix as time
        pass
    dm.set_order_locations(cudf.Series(locs, dtype="int32"))
    if pairs and PAIRS:
        m = len(pick)
        dm.set_pickup_delivery_pairs(cudf.Series(list(range(m)), dtype="int32"),
                                     cudf.Series(list(range(m, 2 * m)), dtype="int32"))
        dm.add_capacity_dimension("load", cudf.Series([1] * m + [-1] * m, dtype="int32"),
                                  cudf.Series([2 * n], dtype="int32"))
    if windows:
        dm.set_order_time_windows(cudf.Series([A[c] for c in locs], dtype="int32"),
                                  cudf.Series([B[c] for c in locs], dtype="int32"))
        dm.set_vehicle_time_windows(cudf.Series([0], dtype="int32"), cudf.Series([B[0]], dtype="int32"))
    settings = routing.SolverSettings()
    settings.set_time_limit(time_limit)
    import os, tempfile
    curve_file = os.path.join(tempfile.gettempdir(), "best.csv")
    try:                                    # the anytime curve: best objective found so far, every 0.5 s
        settings.dump_best_results(curve_file, 0.5)
    except Exception:
        curve_file = None
    sol = routing.Solve(dm, settings)
    curve = ""
    if curve_file and os.path.exists(curve_file):
        curve = open(curve_file).read()[-4000:]
        os.remove(curve_file)
    status = int(sol.get_status())
    message = ""
    for getter in ("get_error_message", "get_message"):
        try:
            message = str(getattr(sol, getter)())[:300]
            break
        except Exception:
            pass
    walk = []
    if status == 0:
        route = sol.get_route().to_pandas()
        for x in route["location"].tolist():
            if not walk or walk[-1] != int(x):           # a city visited twice in a row is one visit
                walk.append(int(x))
        if len(walk) > 1 and walk[-1] == 0:
            walk = walk[:-1]
    return {"walk": walk, "status": status, "message": message, "curve": curve,
            "objective": float(sol.get_total_objective()) if status == 0 else None}


@app.function(gpu="T4", image=image, timeout=1200, scaledown_window=2)
def solve_many(instances, time_limit=10, perm=0):
    """Each instance {"D", "A", "B", "PAIRS"}: with the pairs as pickup and delivery, and if cuOpt
    refuses that, without them. Returns per instance the walk, cuOpt's status and objective, which
    mode was used, the seconds, and any error."""
    import subprocess
    t_start = time.time()
    from cuopt import routing  # noqa: F401 — loaded once here, so its cost is measured apart
    init_seconds = round(time.time() - t_start, 2)
    gpu = subprocess.run(["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip()
    out = []
    import random
    for inst in instances:
        t0 = time.time()
        relabel = None
        if perm:                                   # the same problem, its cities numbered anew (0 stays the depot)
            n = len(inst["D"])
            order = list(range(1, n))
            random.Random(perm).shuffle(order)
            relabel = [0] + order                   # new label j is old city relabel[j]
            pos = {c: j for j, c in enumerate(relabel)}
            inst = {"D": [[inst["D"][relabel[i]][relabel[j]] for j in range(n)] for i in range(n)],
                    "A": [inst["A"][c] for c in relabel], "B": [inst["B"][c] for c in relabel],
                    "PAIRS": [[pos[a], pos[b]] for a, b in inst.get("PAIRS", [])]}
        r, err, tried = None, "", []
        for pairs, windows in ((True, True), (False, True), (False, False)):
            try:
                r = _solve(inst["D"], inst["A"], inst["B"], inst.get("PAIRS", []), time_limit, pairs, windows)
            except Exception as e:                      # noqa: BLE001 — reported, then the next mode
                r = None
                err = f"{type(e).__name__}: {e}"[:300]
            tried.append({"pairs": pairs, "windows": windows,
                          "status": r["status"] if r else None, "message": r["message"] if r else err})
            if r and r["walk"]:
                r["pairs"], r["windows"] = pairs and bool(inst.get("PAIRS")), windows
                break
        if r and not r["walk"]:
            r = None
        r = r or {"walk": [], "status": -1, "objective": None, "pairs": False, "windows": False}
        if relabel and r["walk"]:
            r["walk"] = [relabel[j] for j in r["walk"]]
        r.update(seconds=round(time.time() - t0, 2), error=err if not r["walk"] else "", gpu=gpu, tried=tried,
                 perm=perm, time_limit=time_limit, init_seconds=init_seconds)
        out.append(r)
    return out


# --- TSPLIB: a plain symmetric tour from coordinates (tsplib_bench.py) -------------------------------
# The caller sends coordinates, not a matrix (35 million entries for rl5915); the matrix is built here
# by tsplib.matrix, TSPLIB's metric in float64 by blocks, and given to cuOpt as float32 (exact: every
# entry of the ladder is under 2**24). The caller judges every tour again by tsplib.length.
tsp_image = image.add_local_python_source("tsplib")


def _solve_tsp(M, time_limit):
    """One tour through all cities from city 0: one vehicle, every other city an order, no windows."""
    import cudf
    import numpy as np
    from cuopt import routing
    n = len(M)
    dm = routing.DataModel(n, 1, n - 1)
    Mf = M.astype(np.float32)
    how = "cupy"
    try:
        import cupy as cp
        dm.add_cost_matrix(cp.asarray(Mf))
    except Exception:                                   # noqa: BLE001 — releases that take only a DataFrame
        how = "cudf"
        dm.add_cost_matrix(cudf.DataFrame(Mf))
    dm.set_order_locations(cudf.Series(np.arange(1, n, dtype=np.int32)))
    settings = routing.SolverSettings()
    settings.set_time_limit(time_limit)
    sol = routing.Solve(dm, settings)
    status = int(sol.get_status())
    message = ""
    for getter in ("get_error_message", "get_message"):
        try:
            message = str(getattr(sol, getter)())[:300]
            break
        except Exception:                               # noqa: BLE001
            pass
    route = sol.get_route().to_pandas()["location"].tolist() if status == 0 else []
    return {"route": route, "status": status, "message": message, "matrix_as": how,
            "objective": float(sol.get_total_objective()) if status == 0 else None}


@app.function(gpu="T4", image=tsp_image, timeout=3600, memory=8192, scaledown_window=2)
def solve_coords(name, xy, kind, limits, perm=0):
    """solve_tsplib on a T4."""
    return solve_tsplib(name, xy, kind, limits, perm)


@app.function(gpu="L4", image=tsp_image, timeout=3600, memory=8192, scaledown_window=2)
def solve_coords_l4(name, xy, kind, limits, perm=0):
    """solve_tsplib on an L4 (more shared memory per multiprocessor than a T4)."""
    return solve_tsplib(name, xy, kind, limits, perm)


@app.function(gpu="A100", image=tsp_image, timeout=3600, memory=8192, scaledown_window=2)
def solve_coords_a100(name, xy, kind, limits, perm=0):
    """solve_tsplib on an A100 (the most shared memory of the three)."""
    return solve_tsplib(name, xy, kind, limits, perm)


def solve_tsplib(name, xy, kind, limits, perm=0):
    """One TSPLIB instance, its cities numbered anew by perm (0: as given), solved once per time limit.
    Returns per limit the tour (original cities), cuOpt's status and objective, the seconds, the GPU's
    memory in use after the solve, and the seconds to load cuOpt and to build the matrix."""
    import subprocess
    import tsplib
    t_start = time.time()
    from cuopt import routing  # noqa: F401
    init_seconds = round(time.time() - t_start, 2)
    smi = lambda q: subprocess.run(["nvidia-smi", f"--query-gpu={q}", "--format=csv,noheader"],
                                   capture_output=True, text=True).stdout.strip()
    gpu = smi("name")
    order = tsplib.relabel(len(xy), perm)
    t0 = time.time()
    M = tsplib.matrix([xy[c] for c in order], kind)
    matrix_seconds = round(time.time() - t0, 2)
    out = []
    for lim in limits:
        t1 = time.time()
        try:
            r = _solve_tsp(M, lim)
            err = ""
        except Exception as e:                          # noqa: BLE001 — reported to the caller
            r = {"route": [], "status": -1, "message": "", "objective": None, "matrix_as": ""}
            err = f"{type(e).__name__}: {e}"[:300]
        route = r.pop("route")
        tour = tsplib.tour_from_route(route, order) if route else []
        r.update(name=name, perm=perm, time_limit=lim, tour=tour, seconds=round(time.time() - t1, 2),
                 error=err, gpu=gpu, gpu_memory=smi("memory.used,memory.total"),
                 init_seconds=init_seconds, matrix_seconds=matrix_seconds)
        out.append(r)
    return out


# --- Open paths: a part of a large tour, from a given entry city to a given exit city ---------------
def _solve_path(M, start, end, time_limit):
    """One open path through all locations from start to end: one vehicle with start and end set."""
    import cudf
    import numpy as np
    from cuopt import routing
    n = len(M)
    dm = routing.DataModel(n, 1, n - 2)
    dm.add_cost_matrix(cudf.DataFrame(M.astype(np.float32)))
    dm.set_order_locations(cudf.Series([c for c in range(n) if c not in (start, end)], dtype="int32"))
    dm.set_vehicle_locations(cudf.Series([start], dtype="int32"), cudf.Series([end], dtype="int32"))
    settings = routing.SolverSettings()
    settings.set_time_limit(time_limit)
    sol = routing.Solve(dm, settings)
    status = int(sol.get_status())
    message = ""
    for getter in ("get_error_message", "get_message"):
        try:
            message = str(getattr(sol, getter)())[:300]
            break
        except Exception:                               # noqa: BLE001
            pass
    route = sol.get_route().to_pandas()["location"].tolist() if status == 0 else []
    return {"route": route, "status": status, "message": message,
            "objective": float(sol.get_total_objective()) if status == 0 else None}


@app.function(gpu="T4", image=tsp_image, timeout=3600, memory=8192, scaledown_window=2)
def solve_part(name, xy, kind, start, end, limits, perm=0):
    """A part of a tour as an open path from xy[start] to xy[end], once per time limit; the locations
    renumbered by perm. Returns per limit the path in the part's own indices, status, objective, seconds."""
    import tsplib
    t_start = time.time()
    from cuopt import routing  # noqa: F401
    init_seconds = round(time.time() - t_start, 2)
    order = tsplib.shuffled(len(xy), perm)
    pos = {c: j for j, c in enumerate(order)}
    M = tsplib.matrix([xy[c] for c in order], kind)
    out = []
    for lim in limits:
        t1 = time.time()
        try:
            r = _solve_path(M, pos[start], pos[end], lim)
            err = ""
        except Exception as e:                          # noqa: BLE001
            r = {"route": [], "status": -1, "message": "", "objective": None}
            err = f"{type(e).__name__}: {e}"[:300]
        route = r.pop("route")
        r.update(name=name, perm=perm, time_limit=lim, path=tsplib.path_from_route(route, order) if route else [],
                 seconds=round(time.time() - t1, 2), error=err, init_seconds=init_seconds)
        out.append(r)
    return out
