def next_action(stage, floor, moving, door) -> str:
    """Choose one action toward the second-floor stargazing lounge."""
    if stage == "outside":
        return "approach"
    if stage == "lounge":
        return "done"
    if stage not in ("lobby", "cabin"):
        raise ValueError(f"unknown stage: {stage}")
    if moving:
        return "wait"
    if stage == "lobby":
        return "enter" if floor == 1 and door == "open" else "call"
    if floor == 1:
        return "ride"
    if floor == 2 and door == "open":
        return "exit"
    return "wait"
