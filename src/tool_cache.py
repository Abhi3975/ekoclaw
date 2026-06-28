"""Simple in-memory cache for tool call results within an agent session."""

from functools import lru_cache

@lru_cache(maxsize=128)
def cached_tool_call(tool_name: str, input_hash: str):
    """Return cached result keyed by tool name and hashed input."""
    raise NotImplementedError("Override with actual tool dispatch.")

