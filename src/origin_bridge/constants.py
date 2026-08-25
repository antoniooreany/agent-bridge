"""Centralized constants for Origin Bridge.

Avoids magic numbers and hardcoded configuration across all components.
"""

# Default Loop Settings
DEFAULT_STOP_WORD: str = "ЗАВершено"
DEFAULT_MAX_ROUNDS: int = 20
DEFAULT_ROUND_DELAY_SECONDS: float = 1.0

# Perplexity API Defaults
DEFAULT_PERPLEXITY_MODEL: str = "sonar-pro"
PERPLEXITY_API_URL: str = "https://api.perplexity.ai/chat/completions"
DEFAULT_HTTP_TIMEOUT_SECONDS: float = 120.0

# HTTP Status Codes
HTTP_STATUS_OK: int = 200
HTTP_STATUS_UNAUTHORIZED: int = 401
HTTP_STATUS_FORBIDDEN: int = 403

# String Preview Limit for Logging
LOG_PREVIEW_LIMIT: int = 200
