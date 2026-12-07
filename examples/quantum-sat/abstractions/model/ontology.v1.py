def omega(answers, checks, models, CLAUSES, N):
    # [ω] One model is enough: after it, ⊥. Before it, the first sampled assignment that satisfies
    # every clause, if a complete answer holds one.
    if models > 0:
        return None
    return first_model(answers, checks, CLAUSES, N)
