def omega(T, obs_last, obs_n, res_n):
    # [ω] one result per observation: whether it reaches the threshold T of the rule in force
    if res_n < obs_n:
        return {"h": obs_n, "o": obs_last[0], "pass": obs_last[0] >= T}
    return None
