def tau(K, k, w):
    # [τ] at most K reports, each one draw below 10
    return k < K and len(w) == 1 and 0 <= w[0] < 10
