"""Retry wrapper for Gemini API calls with exponential backoff."""

import time
import logging

logger = logging.getLogger(__name__)

def call_with_retry(fn, max_retries=3, backoff=2):
    for attempt in range(max_retries):
        try:
            return fn()
        except Exception as e:
            if attempt == max_retries - 1:
                raise
            wait = backoff ** attempt
            logger.warning(f"Retry {attempt+1}/{max_retries} after {wait}s: {e}")
            time.sleep(wait)

