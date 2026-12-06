def omega(FRAME, k, SYSTEM, FRAME_TASK, FRAME_EFFORT, KEY, D, A, B, PAIRS):
    # [ω] The input of the one deep call, or None (⊥): not asked without FRAME, nor a second time.
    if not FRAME or k > 0:
        return None
    return frame_request(static_prefix(SYSTEM, D, A, B, PAIRS), FRAME_TASK, FRAME_EFFORT, KEY)
