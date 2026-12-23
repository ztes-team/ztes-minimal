def omega(V, readings):
    # [ω] the next reading of the list V, while one is left
    return {"v": V[readings]} if readings < len(V) else None
