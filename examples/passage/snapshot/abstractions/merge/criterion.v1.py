def tau(P, l1, l2, l3, l4, total, prev, k, w):
    # [τ] the round lists exactly the members whose latest report is present
    xs = [l1, l2, l3, l4]
    present = [j + 1 for j in range(len(xs)) if xs[j][0] < P]
    return total > prev["seen"] and w == {"r": k + 1, "present": present, "seen": total}
