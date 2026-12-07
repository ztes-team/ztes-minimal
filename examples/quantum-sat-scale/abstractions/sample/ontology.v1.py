def omega(asked, checks, CALLS, INSTANCES, JOBS, SHOTS, SEED):
    # [ω] The input of the quantum service for the next call: every circuit of JOBS[asked], measured
    # SHOTS times, with the options of the job. ⊥ (None) while the last answer has no verdict yet.
    return batch_request(asked, checks, CALLS, INSTANCES, JOBS, SHOTS, SEED)
