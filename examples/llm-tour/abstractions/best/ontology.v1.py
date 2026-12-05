def omega(checks, best):
    # [ω] The shortest feasible checked tour (the earliest among equals), if it improves the
    # recorded best. It is read from the whole lineage, so the result does not depend on the order
    # in which the abstractions are invoked.
    shortest = None
    for c in checks:
        if c["feasible"] and (shortest is None or c["length"] < shortest["length"]):
            shortest = c
    if shortest is None or shortest["length"] >= best["length"]:
        return None
    return {"call": shortest["call"], "walk": shortest["walk"], "length": shortest["length"]}
