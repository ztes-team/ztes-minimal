def omega(SCHED, res_last, res_n, ant_n):
    # [ω] after the result of a generation: name the threshold of the rule of the next one
    if ant_n < res_n:
        return {"h": res_n, "next": SCHED[res_n], "passed": res_last["pass"]}
    return None
