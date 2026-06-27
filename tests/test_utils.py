"""Unit tests for utility modules."""

import pytest
from src.gemini_retry import call_with_retry
from src.config_validator import validate_env

def test_retry_succeeds_on_first_attempt():
    result = call_with_retry(lambda: "ok")
    assert result == "ok"

def test_retry_raises_after_max_retries():
    with pytest.raises(ValueError):
        call_with_retry(lambda: (_ for _ in ()).throw(ValueError("fail")), max_retries=2)

