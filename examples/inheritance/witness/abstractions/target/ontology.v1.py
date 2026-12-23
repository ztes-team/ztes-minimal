def omega(latest, done):
    # [ω] ok, once beta has a reading; the candidate does not depend on its value
    return {"ok": True} if done == 0 and latest["v"] != 0 else None
