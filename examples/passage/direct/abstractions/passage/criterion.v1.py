def tau(P, l1, l2, l3, l4, c1, c2, c3, c4, k, w):
    # [τ] once, and every latest report is present
    return k == 0 and all(x[0] < P for x in [l1, l2, l3, l4]) and w == {"round": 0, "at": [c1, c2, c3, c4]}
