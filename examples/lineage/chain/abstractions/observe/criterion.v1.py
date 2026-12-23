def tau(G, obs_n, stw_n, w):
    # [τ] one observation per generation, once the rule of the generation is in force; at most G
    return obs_n == stw_n and obs_n < G and len(w) == 1 and 0 <= w[0] < 10
