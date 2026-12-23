def omega(P, l1, l2, l3, l4, total, prev, k):
    # [ω] the members whose latest report is present, recorded after a new report (Principle R)
    xs = [l1, l2, l3, l4]
    present = [j + 1 for j in range(len(xs)) if xs[j][0] < P]
    return {"r": k + 1, "present": present, "seen": total} if total > prev["seen"] else None
