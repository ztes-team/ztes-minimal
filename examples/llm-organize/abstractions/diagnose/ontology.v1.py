def omega(DIAGNOSE, k, stalls, repairs, best, STALL, R, SYSTEM, DIAGNOSE_TASK, DIAG_EFFORT, KEY, D, A, B, PAIRS):
    # [ω] The input of a diagnosis, or None (⊥): only while the best tour is the last stall (the search is
    # stuck there), after the previous diagnosis has its repair, and not after STALL repairs in a row that
    # did not improve. The request lists what earlier diagnoses took out and what that gave.
    if not DIAGNOSE or len(stalls) == 0 or len(repairs) < k or best["walk"] != stalls[-1]["walk"]:
        return None
    if k >= STALL and not any([r["improved"] for r in repairs[k - STALL:]]):
        return None
    return diagnose_request(static_prefix(SYSTEM, D, A, B, PAIRS), stalls[-1], repairs, DIAGNOSE_TASK, R, DIAG_EFFORT, D, A, B, KEY)
