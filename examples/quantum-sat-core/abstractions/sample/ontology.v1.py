def omega(asked, stalls, CIRCUITS, SHOTS, SEED):
    # [ω] The batch for stall number asked, once it is recorded.
    if asked >= len(stalls):
        return None
    return sample_request(stalls[asked], CIRCUITS, SHOTS, SEED)
