"""Centralized constants for Agent Bridge.

Avoids magic numbers and hardcoded configuration across all components.
"""

# Default Loop Settings
DEFAULT_STOP_WORD: str = "[[BRIDGE_DONE]]"
DEFAULT_MAX_ROUNDS: int = 6
DEFAULT_ROUND_DELAY_SECONDS: float = 1.0

# Supported Providers in v1 Scope
PROVIDER_MOCK: str = "mock"
PROVIDER_OPENAI: str = "openai"
PROVIDER_GEMINI: str = "gemini"
PROVIDER_OLLAMA: str = "ollama"

# Future Extension Providers
PROVIDER_CLAUDE: str = "claude"
PROVIDER_PERPLEXITY: str = "perplexity"

SUPPORTED_PROVIDERS = (
    PROVIDER_MOCK,
    PROVIDER_OPENAI,
    PROVIDER_GEMINI,
    PROVIDER_OLLAMA,
)

# Default Models per Provider
DEFAULT_OPENAI_MODEL: str = "gpt-4o"
DEFAULT_GEMINI_MODEL: str = "gemini-2.5-pro"
DEFAULT_OLLAMA_MODEL: str = "qwen2.5-coder"
DEFAULT_MOCK_MODEL: str = "mock-agent-v1"
DEFAULT_CLAUDE_MODEL: str = "claude-3-7-sonnet-20250219"
DEFAULT_PERPLEXITY_MODEL: str = "sonar-pro"

# Endpoints
OPENAI_API_URL: str = "https://api.openai.com/v1/chat/completions"
GEMINI_OPENAI_COMPAT_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
GEMINI_API_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/models"
OLLAMA_API_URL: str = "http://localhost:11434/api/chat"
OLLAMA_OPENAI_COMPAT_URL: str = "http://localhost:11434/v1/chat/completions"
CLAUDE_API_URL: str = "https://api.anthropic.com/v1/messages"
PERPLEXITY_API_URL: str = "https://api.perplexity.ai/chat/completions"

# Headers & Tokens
CLAUDE_API_VERSION: str = "2023-06-01"
DEFAULT_CLAUDE_MAX_TOKENS: int = 4096

# Timeouts & Limits
DEFAULT_HTTP_TIMEOUT_SECONDS: float = 120.0
LOG_PREVIEW_LIMIT: int = 200

# UI Server Settings
DEFAULT_UI_HOST: str = "127.0.0.1"
DEFAULT_UI_PORT: int = 8765

# HTTP Status Codes
HTTP_STATUS_OK: int = 200
HTTP_STATUS_BAD_REQUEST: int = 400
HTTP_STATUS_UNAUTHORIZED: int = 401
HTTP_STATUS_FORBIDDEN: int = 403
HTTP_STATUS_NOT_FOUND: int = 404
HTTP_STATUS_TOO_MANY_REQUESTS: int = 429
HTTP_STATUS_INTERNAL_SERVER_ERROR: int = 500
