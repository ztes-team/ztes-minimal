def tau(latest, done, w):
    # [τ] the latest reading of beta is odd: every reading V allows passes, so the verdict alone
    # cannot tell which reading was tested
    return done == 0 and w == {"ok": True} and latest["v"] % 2 == 1
