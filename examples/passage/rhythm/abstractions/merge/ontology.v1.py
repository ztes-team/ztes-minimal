def omega(P, a1, a2, a3, a4, k):
    # [ω] round k + 1, once every member has made k + 1 reports
    xs = [a1, a2, a3, a4]
    if all(len(a) > k for a in xs):
        return {"r": k + 1, "present": [j + 1 for j in range(len(xs)) if xs[j][k][0] < P], "seen": k + 1}
    return None
