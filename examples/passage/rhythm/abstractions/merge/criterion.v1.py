def tau(P, a1, a2, a3, a4, k, w):
    # [τ] the round pairs the (k + 1)-th report of every member
    xs = [a1, a2, a3, a4]
    return all(len(a) > k for a in xs) and w == {"r": k + 1, "present": [j + 1 for j in range(len(xs)) if xs[j][k][0] < P], "seen": k + 1}
