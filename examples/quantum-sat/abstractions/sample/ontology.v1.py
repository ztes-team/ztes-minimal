def omega(asked, checks, CALLS, N, CLAUSES, PLAN, SHOTS, SEED):
    # [ω] The input of the quantum service for the next call: the circuit of PLAN[asked] on N
    # qubits, measured SHOTS times. ⊥ (None) while the last answer has no verdict yet.
    return sample_request(asked, checks, CALLS, N, CLAUSES, PLAN, SHOTS, SEED)
