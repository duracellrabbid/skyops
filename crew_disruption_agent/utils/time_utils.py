"""Time conversion utilities."""


def time_to_minutes(time_str: str) -> int:
    """Convert 'HH:MM' to minutes from midnight.
    
    Args:
        time_str: Time in 'HH:MM' format
    
    Returns:
        Minutes from midnight (0-1440)
    
    Example:
        time_to_minutes("14:30") → 870
    """
    hours, minutes = map(int, time_str.split(':'))
    return hours * 60 + minutes


def minutes_to_time(minutes: int) -> str:
    """Convert minutes from midnight to 'HH:MM'.
    
    Args:
        minutes: Minutes from midnight
    
    Returns:
        Time in 'HH:MM' format
    
    Example:
        minutes_to_time(870) → "14:30"
    """
    hours = minutes // 60
    mins = minutes % 60
    return f"{hours:02d}:{mins:02d}"


def time_diff_hours(from_time: str, to_time: str) -> float:
    """Calculate hours between two times.
    
    Args:
        from_time: Start time in 'HH:MM'
        to_time: End time in 'HH:MM'
    
    Returns:
        Hours between times (can be negative)
    
    Example:
        time_diff_hours("08:00", "18:30") → 10.5
    """
    from_min = time_to_minutes(from_time)
    to_min = time_to_minutes(to_time)
    return (to_min - from_min) / 60
