def tau(others, w):
    # [τ] at most one event
    return others == 0 and w == {"g": 1}
