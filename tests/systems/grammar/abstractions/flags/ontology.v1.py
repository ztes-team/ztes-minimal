def omega(xs, mine, three):
    if mine > 0 or len(xs) < 5:
        return None                      # ⊥: once, and only after five ticks
    total: Fraction = Fraction(0)        # an annotated assignment
    for x in xs:
        if x > 9:
            break
        total += x
    else:
        total += 100                     # for … else: no tick exceeded 9
    return {"sum": total, "three": three, "big": (k := len(xs)) >= 5 and k == 5}
