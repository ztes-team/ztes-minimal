def omega(asked, checks, CALLS, SYSTEM, REQUEST):
    # [ω] The input of the language model for the next call: the request, and the best feasible
    # tour among the verdicts so far, if there is one. ⊥ (None) while the last answer has no verdict
    # yet, so that every request is written from a horizon that holds every earlier verdict.
    return request(asked, checks, CALLS, SYSTEM, REQUEST)
