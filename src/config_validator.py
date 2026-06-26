"""Validate required environment variables on startup."""

import os

REQUIRED_VARS = [
    "GEMINI_API_KEY",
    "DATABASE_URL",
    "LOG_LEVEL",
]

def validate_env():
    missing = [v for v in REQUIRED_VARS if not os.getenv(v)]
    if missing:
        raise EnvironmentError(f"Missing required env vars: {missing}")

if __name__ == "__main__":
    validate_env()
    print("All environment variables validated.")

