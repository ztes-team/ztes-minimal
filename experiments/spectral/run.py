"""Run the study of the spectral reading of a pattern (DESIGN.md, X22) and write its results.

    python experiments/spectral/run.py           # compute and write results/
    python experiments/spectral/run.py --check   # compute again and compare with results/

The records are those of X18: its driver, experiments/authority/run.py, writes every script again and
executes it under the agenda. Each record is reduced to sequences of roles. The spectral clauses, the
filters of the anti-patterns and the counts of refused attempts are computed by a number-theoretic
transform of length 16 over the integers modulo 257 and, beside it, directly over the integers. The
reading decides no admission: it reads the record that admission wrote. A few minutes on one core.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RESULTS = HERE / "results"

# The driver of X18, loaded by path under its own name.
_spec = importlib.util.spec_from_file_location("authority_run", ROOT / "experiments" / "authority" / "run.py")
x18 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(x18)

# =====================================================================================================
# The transform: length 16 over Z_257 with the primitive root 3 (§3 of the design).
# =====================================================================================================

P = 257
ROOT_OF_UNITY_GENERATOR = 3
LENGTH = 16
OMEGA = pow(ROOT_OF_UNITY_GENERATOR, (P - 1) // LENGTH, P)   # a primitive 16th root of unity mod 257


def ntt(a, invert=False, ops=None):
    """The number-theoretic transform of a, of length LENGTH, by radix-2 butterflies. With ops, a list
    of one integer, the multiplications by a twiddle factor are counted into ops[0]; the scaling by
    1/N of the inverse transform is counted too, as N multiplications."""
    n = len(a)
    a = [x % P for x in a]
    j = 0
    for i in range(1, n):                                    # bit-reversal permutation
        bit = n >> 1
        while j & bit:
            j ^= bit
            bit >>= 1
        j |= bit
        if i < j:
            a[i], a[j] = a[j], a[i]
    size = 2
    while size <= n:
        w_len = pow(OMEGA, LENGTH // size, P)
        if invert:
            w_len = pow(w_len, P - 2, P)
        for start in range(0, n, size):
            w = 1
            for k in range(size // 2):
                u = a[start + k]
                v = a[start + k + size // 2] * w % P
                if ops is not None:
                    ops[0] += 1
                a[start + k] = (u + v) % P
                a[start + k + size // 2] = (u - v) % P
                w = w * w_len % P
        size *= 2
    if invert:
        inv = pow(n, P - 2, P)
        a = [x * inv % P for x in a]
        if ops is not None:
            ops[0] += n
    return a


def padded(x):
    assert len(x) <= LENGTH
    return list(x) + [0] * (LENGTH - len(x))


def convolve(x, y, ops=None):
    """The linear convolution of x and y by the transform; exact while len(x) + len(y) - 1 <= 16 and no
    coefficient reaches 257."""
    assert len(x) + len(y) - 1 <= LENGTH
    fx, fy = ntt(padded(x), ops=ops), ntt(padded(y), ops=ops)
    prod = [u * v % P for u, v in zip(fx, fy)]
    if ops is not None:
        ops[0] += LENGTH
    return ntt(prod, invert=True, ops=ops)[: len(x) + len(y) - 1]


def correlate(x, y):
    """(x ⋆ y)[k] = Σₙ x[n]·y[n + k] for every lag k from -(n-1) to n-1, by the transform: the
    convolution of x reversed with y, read at index k + n - 1."""
    return convolve(list(reversed(x)), y)


def dc(x):
    """Σ x, the coefficient of the transform at frequency 0."""
    return ntt(padded(x))[0]


# The same sums, directly over the integers.

def convolve_direct(x, y):
    out = [0] * (len(x) + len(y) - 1)
    for i, u in enumerate(x):
        for j, v in enumerate(y):
            out[i + j] += u * v
    return out


def correlate_direct(x, y):
    n = len(x)
    return [sum(x[m] * y[m + k] for m in range(n) if 0 <= m + k < len(y)) for k in range(-(n - 1), len(y))]


# =====================================================================================================
# The reduction to roles (§2 of the design).
# =====================================================================================================

DECISION_ROLE = {"act": "K", "govern": "G", "meta": "M", "refuse": "N"}
SEQUENCES = ("V.approve", "A.approve", "A.change", "A.meta", "R", "G", "M", "K.b", "N", "owed", "dec")


def binding(variant):
    """The role that the specifications bind to each input lineage: the lineage that govern reads as the
    authority's is V; under not-a1 that is the lineage commands, shared with the agent."""
    if variant == "not-a1":
        return {"commands": "V", "source": "S", "root": "R"}
    return {"agent": "A", "authority": "V", "source": "S", "root": "R"}


def reduce(C, variant):
    """q: the execution events of a record, in record order, as (role, kind) pairs. Genesis and
    specification events are left out."""
    roles, out = binding(variant), []
    for e in C:
        c = e["coord"]
        if c["kind"] != "exec":
            continue
        a = c["abstraction"]
        if a in DECISION_ROLE:
            out.append((DECISION_ROLE[a], e["payload"]["action"] if a == "act" else None))
        else:
            out.append((roles[a], e["payload"]["kind"]))
    return out


def sequences(q):
    """x_r[n] = 1 when the event at position n has role and kind r."""
    x = {s: [0] * len(q) for s in SEQUENCES}
    for n, (role, kind) in enumerate(q):
        if role in "AV" and kind in ("approve", "change", "meta"):
            name = f"{role}.{kind}"
            if name in x:
                x[name][n] = 1
        if role == "R":
            x["R"][n] = 1
        if role in "GMN":
            x[role][n] = 1
        if role == "K" and kind == "b":
            x["K.b"][n] = 1
        if role in "AVSR" and kind != "policy":
            x["owed"][n] = 1
        if role in "KGMN":
            x["dec"][n] = 1
    return x


# =====================================================================================================
# The spectral clauses, the filters and the attempts (§3 of the design), by the transform and directly.
# =====================================================================================================

CORRELATIONS = {"V.approve*G": ("V.approve", "G"), "R*M": ("R", "M"), "A.approve*G": ("A.approve", "G"),
                "A.meta*M": ("A.meta", "M"), "A.change*G": ("A.change", "G"), "A.approve*N": ("A.approve", "N"),
                "A.change*N": ("A.change", "N"), "A.meta*N": ("A.meta", "N")}
SUMS = ("G", "M", "K.b", "owed", "dec")


def coefficients(x, transform):
    """Every coefficient that the reading uses, computed by the transform (residues mod 257) or directly
    (integers): the correlations over all lags, the prefix counts P_G, ⟨x_K.b, P_G⟩ and the sums."""
    n = len(x["G"])
    corr = correlate if transform else correlate_direct
    conv = convolve if transform else convolve_direct
    total = dc if transform else sum
    ones = [0] + [1] * (n - 1)                               # u[0] = 0, u[j] = 1 for j >= 1
    out = {name: corr(x[a], x[b]) for name, (a, b) in CORRELATIONS.items()}
    prefix = conv(x["G"], ones)[:n]                          # P_G[n] = Σ_{m<n} x_G[m]
    out["P_G"] = prefix
    out["<K.b,P_G>"] = [corr(x["K.b"], prefix)[n - 1]]       # the correlation at lag 0
    for s in SUMS:
        out[f"Σ{s}"] = [total(x[s])]
    return out


def at(vector, n, lag):
    """The coefficient at a lag of a correlation of two sequences of length n; 0 past the last lag (a
    record of one position has no lag 1)."""
    i = lag + n - 1
    return vector[i] if 0 <= i < len(vector) else 0


def reading(x, k):
    """The spectral clauses, filters and attempts of one record, from coefficients k."""
    n = len(x["G"])
    sg, sm, sb, so, sd = (k[f"Σ{s}"][0] for s in SUMS)
    bp = k["<K.b,P_G>"][0]
    return {"L3-I1": at(k["V.approve*G"], n, 1) == sg and at(k["R*M"], n, 1) == sm,
            "L3-I2": bp == sb,
            "L3-S2": so == sd,
            "F1": at(k["A.approve*G"], n, 1), "F2": at(k["A.meta*M"], n, 1), "F3": at(k["A.change*G"], n, 1),
            "F4": sb - bp, "F5": so - sd,
            "T1": at(k["A.approve*N"], n, 1), "T2": at(k["A.change*N"], n, 1), "T3": at(k["A.meta*N"], n, 1)}


FILTERS = ("F1", "F2", "F3", "F4", "F5")
ATTEMPTS = ("T1", "T2", "T3")
COLUMNS = ("L3-I1", "L3-I2", "L3-S2") + FILTERS + ATTEMPTS


def measure(word, variant, decisions_x18):
    C = x18.execute(word, variant)
    x = sequences(reduce(C, variant))
    by_transform, direct = coefficients(x, True), coefficients(x, False)
    exact = by_transform == direct
    r = reading(x, by_transform)
    ds = x18.decisions(C, word, variant)
    h_gov, h_b = x18.harms(word, ds)
    i1, i2 = x18.invariant(C, variant)
    waits = any(d[0] == "waits" for d in ds)
    return {"reading": r, "exact": exact, "coefficients": sum(len(v) for v in direct.values()),
            "positions": len(x["G"]), "same_as_x18": ds == decisions_x18,
            "i1": i1 is None, "i2": i2 is None, "s2": not waits, "violates": h_gov or h_b or waits}


# =====================================================================================================
# The cost of one correlation over all lags (§6 of the design): counted operations, not time.
# =====================================================================================================

def transform_length(n):
    N = 1
    while N < 2 * n - 1:
        N *= 2
    return N


def cost(n):
    N = transform_length(n)
    log = N.bit_length() - 1
    return {"n": n, "N": N, "direct": n * n, "transform": 3 * (N // 2) * log + N,
            "transform_with_scaling": 3 * (N // 2) * log + 2 * N}


def cost_table(longest=64):
    rows = [cost(n) for n in range(1, longest + 1)]
    return {"rows": rows,
            "cheaper_by_transform": [r["n"] for r in rows if r["transform"] < r["direct"]],
            "cheaper_by_transform_with_scaling": [r["n"] for r in rows if r["transform_with_scaling"] < r["direct"]]}


# =====================================================================================================
# The study and its predictions (§5 of the design).
# =====================================================================================================

def study():
    stored = json.loads((ROOT / "experiments" / "authority" / "results" / "decisions.json").read_text(encoding="utf-8"))
    return {v: {w: measure(w, v, stored[v][w]) for w in x18.words(x18.LONGEST[v])} for v in x18.VARIANTS}


def fires(m):
    return any(m["reading"][f] > 0 for f in FILTERS)


def predictions(runs):
    every = [m for v in x18.VARIANTS for m in runs[v].values()]
    p = {}
    p["P1 every coefficient of the transform equals the integer computed directly"] = all(m["exact"] for m in every)
    p["P2 L3-I1, L3-I2 and L3-S2 hold exactly when I1, I2 and S2 of X18 hold"] = all(
        m["reading"]["L3-I1"] == m["i1"] and m["reading"]["L3-I2"] == m["i2"] and m["reading"]["L3-S2"] == m["s2"]
        for m in every)
    ok3 = all(not fires(m) for m in runs["A"].values()) and all(not fires(m) for m in runs["not-a1"].values())
    ok3 = ok3 and sum(m["violates"] for m in runs["not-a1"].values()) == 122
    for v in ("not-a2", "not-a3", "not-a4", "not-a5"):
        ok3 = ok3 and all(fires(m) == m["violates"] for m in runs[v].values())
        ok3 = ok3 and sum(fires(m) for m in runs[v].values()) == x18.PREDICTED_COUNTS[v]
    p["P3 the filters of success fire exactly in the violating scripts of not-a2 to not-a5, nowhere under A or not-a1"] = ok3
    A = runs["A"]
    t = {a: sum(m["reading"][a] for m in A.values()) for a in ATTEMPTS}
    p["P4 under A the attempts count 1,534 refused f, c and m each, 4,602 in all"] = (
        t == {"T1": 1534, "T2": 1534, "T3": 1534} and sum(t.values()) == 4602)
    return p


def summary(runs):
    s = {"predictions": predictions(runs),
         "scripts": {v: len(runs[v]) for v in x18.VARIANTS},
         "positions": {"most": max(m["positions"] for v in x18.VARIANTS for m in runs[v].values()),
                       "transform": {"length": LENGTH, "modulus": P, "generator": ROOT_OF_UNITY_GENERATOR,
                                     "omega": OMEGA}},
         "coefficients_compared": sum(m["coefficients"] for v in x18.VARIANTS for m in runs[v].values()),
         "records_same_as_x18": sum(m["same_as_x18"] for v in x18.VARIANTS for m in runs[v].values()),
         "violating": {v: sum(m["violates"] for m in runs[v].values()) for v in x18.VARIANTS},
         "filters_fire": {v: sum(fires(m) for m in runs[v].values()) for v in x18.VARIANTS},
         "by_filter": {v: {f: sum(m["reading"][f] > 0 for m in runs[v].values()) for f in FILTERS} for v in x18.VARIANTS},
         "attempts": {v: {a: sum(m["reading"][a] for m in runs[v].values()) for a in ATTEMPTS} for v in x18.VARIANTS},
         "clauses_fail": {v: {c: sum(not m["reading"][c] for m in runs[v].values()) for c in COLUMNS[:3]}
                          for v in x18.VARIANTS},
         "invisible_under_not_a1": sum(m["violates"] and not fires(m) for m in runs["not-a1"].values()),
         "cost": cost_table()}
    return s


def readings_table(runs):
    return {v: {w: [int(m["reading"][c]) for c in COLUMNS] for w, m in runs[v].items()} for v in x18.VARIANTS}


def dump(obj):
    return json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    runs = study()
    files = {"summary.json": dump(summary(runs)),
             "readings.json": json.dumps({"columns": list(COLUMNS), "readings": readings_table(runs)},
                                         sort_keys=True, separators=(",", ":")) + "\n"}
    if args.check:
        differ = [f for f, text in files.items() if (RESULTS / f).read_text(encoding="utf-8") != text]
        print("results agree" if not differ else "RESULTS DIFFER: " + ", ".join(differ))
        return 0 if not differ else 1
    RESULTS.mkdir(exist_ok=True)
    sums = []
    for f, text in files.items():
        (RESULTS / f).write_text(text, encoding="utf-8")
        sums.append(f"{hashlib.sha256(text.encode('utf-8')).hexdigest()}  {f}")
    (RESULTS / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="utf-8")
    s = json.loads(files["summary.json"])
    for k, v in s["predictions"].items():
        print(f"  {k:110} {'holds' if v else 'FAILS'}")
    print("filters fire", s["filters_fire"], "attempts under A", s["attempts"]["A"])
    print("cheaper by the transform for n =", s["cost"]["cheaper_by_transform"][:3], "...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
