def omega(P, l1, l2, l3, l4, c1, c2, c3, c4, k):
    # [ω] pass once, when the latest report of every member is present; 'at' names those reports
    if k == 0 and all(x[0] < P for x in [l1, l2, l3, l4]):
        return {"round": 0, "at": [c1, c2, c3, c4]}
    return None
