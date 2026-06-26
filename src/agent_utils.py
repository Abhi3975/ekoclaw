"""Utility helpers for agent state machine."""

def safe_get(data, key, default=None):
    """Safely retrieve a key from a dict, returning default if None."""
    if data is None:
        return default
    return data.get(key, default)

