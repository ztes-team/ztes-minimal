def tau(T, obs_last, obs_n, res_n, w):
    # [τ] the rule in force: one result per observation, and its verdict against the threshold T
    return (res_n < obs_n and w["h"] == obs_n and w["o"] == obs_last[0]
            and w["pass"] == (obs_last[0] >= T))
