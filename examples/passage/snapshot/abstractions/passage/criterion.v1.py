def tau(N, rounds, k, w):
    # [τ] once, at the first complete round recorded by the merge
    full = [x for x in rounds if len(x["present"]) == N]
    return k == 0 and len(full) > 0 and w == {"round": full[0]["r"], "at": []}
