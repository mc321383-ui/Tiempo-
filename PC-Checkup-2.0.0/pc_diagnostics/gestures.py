"""Pure pointer-gesture helpers for the floating icon."""

def is_deliberate_double_click(
    previous_time: float | None,
    current_time: float,
    previous_position: tuple[int, int] | None,
    current_position: tuple[int, int],
    threshold: float = 0.42,
    tolerance: int = 12,
) -> bool:
    """Return True only for two close clicks, never for a drag or a single click."""
    if previous_time is None or previous_position is None:
        return False
    elapsed = current_time - previous_time
    return (
        0 <= elapsed <= threshold
        and abs(current_position[0] - previous_position[0]) <= tolerance
        and abs(current_position[1] - previous_position[1]) <= tolerance
    )
