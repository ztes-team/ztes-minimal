def omega(DIAGNOSE, k, stalls, repairs, diagnoses, best, STALL, R, K, MODES, SYSTEM, DIAGNOSE_TASK, DIAG_EFFORT, KEY, D, A, B, PAIRS):
    # [ω] The input of a diagnosis, or None (⊥): only while the best tour is the last stall (the search is
    # stuck there), after the previous diagnosis has its repair, and not after STALL repairs in a row that
    # did not improve. The request lists what earlier diagnoses took out of this tour and what that gave, and, when
    # MODES is set, where to look first this time.
    if not DIAGNOSE or len(stalls) == 0 or len(repairs) < k or best["walk"] != stalls[-1]["walk"]:
        return None
    if k >= STALL and not any([r["improved"] for r in repairs[k - STALL:]]):
        return None
    return diagnose_request(static_prefix(SYSTEM, D, A, B, PAIRS), stalls[-1], tried_at(stalls[-1]["walk"], repairs, diagnoses), DIAGNOSE_TASK, R, K, MODES, DIAG_EFFORT, D, A, B, KEY)
