def tau(SCHED, res_last, res_n, ant_n, w):
    # [τ] one anticipation per result: the scheduled threshold, and the verdict of the result
    return (ant_n < res_n and w["h"] == res_n and w["next"] == SCHED[res_n]
            and w["passed"] == res_last["pass"])
