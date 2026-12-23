def omega(G, CHANGE, ant_last, ant_n, stw_n):
    # [ω] one governing event per anticipation: the next version of the rule, carried (R1)
    if stw_n < ant_n and stw_n < G:
        return {"h": ant_n, "specifications": CHANGE[2 * stw_n:2 * stw_n + 2]}
    return None
