def omega(N, rounds, k):
    # [ω] pass once, at the first complete round recorded by the merge
    full = [x for x in rounds if len(x["present"]) == N]
    return {"round": full[0]["r"], "at": []} if k == 0 and full else None
