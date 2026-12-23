def tau(V, readings, w):
    # [τ] the next reading of V, and an odd one
    return readings < len(V) and w["v"] == V[readings] and w["v"] % 2 == 1
