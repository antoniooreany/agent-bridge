"""Constants and default configuration parameters for Agent Bridge."""

# Provider identifiers
PROVIDER_MOCK = "mock"
PROVIDER_OPENAI = "openai"
PROVIDER_GEMINI = "gemini"
PROVIDER_OLLAMA = "ollama"
PROVIDER_GROK = "grok"
PROVIDER_DEEPSEEK = "deepseek"
PROVIDER_OPENROUTER = "openrouter"
PROVIDER_MISTRAL = "mistral"
PROVIDER_PERPLEXITY = "perplexity"
PROVIDER_CLAUDE = "claude"

SUPPORTED_PROVIDERS = (
    PROVIDER_MOCK,
    PROVIDER_OPENAI,
    PROVIDER_GEMINI,
    PROVIDER_OLLAMA,
    PROVIDER_GROK,
    PROVIDER_DEEPSEEK,
    PROVIDER_OPENROUTER,
    PROVIDER_MISTRAL,
    PROVIDER_PERPLEXITY,
    PROVIDER_CLAUDE,
)

# API Endpoints
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
GEMINI_OPENAI_COMPAT_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
GEMINI_OPENAI_API_URL = GEMINI_OPENAI_COMPAT_URL
OLLAMA_OPENAI_COMPAT_URL = "http://localhost:11434/v1/chat/completions"
OLLAMA_API_URL = OLLAMA_OPENAI_COMPAT_URL
OLLAMA_TAGS_URL = "http://localhost:11434/api/tags"
GROK_API_URL = "https://api.x.ai/v1/chat/completions"
DEEPSEEK_API_URL = "https://api.deepseek.com/chat/completions"
OPENROUTER_API_URL = "https://openrouter.ai/api/v1/chat/completions"
MISTRAL_API_URL = "https://api.mistral.ai/v1/chat/completions"
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
CLAUDE_API_URL = "https://api.anthropic.com/v1/messages"
CLAUDE_API_VERSION = "2023-06-01"
DEFAULT_CLAUDE_MAX_TOKENS = 4096

# Default Models
DEFAULT_MOCK_MODEL = "mock-agent-v1"
DEFAULT_OPENAI_MODEL = "gpt-4o"
DEFAULT_GEMINI_MODEL = "gemini-3.1-pro-preview"
DEFAULT_OLLAMA_MODEL = "qwen2.5-coder"
DEFAULT_GROK_MODEL = "grok-2-latest"
DEFAULT_DEEPSEEK_MODEL = "deepseek-chat"
DEFAULT_OPENROUTER_MODEL = "anthropic/claude-3.7-sonnet"
DEFAULT_MISTRAL_MODEL = "codestral-latest"
DEFAULT_PERPLEXITY_MODEL = "sonar-pro"
DEFAULT_CLAUDE_MODEL = "claude-3-7-sonnet-20250219"

# Loop & Telemetry Defaults
DEFAULT_MAX_ROUNDS = 6
DEFAULT_STOP_WORD = "[[BRIDGE_DONE]]"
DEFAULT_ROUND_DELAY_SECONDS = 1.0
DEFAULT_HTTP_TIMEOUT_SECONDS = 60.0
DEFAULT_UI_PORT = 8765
DEFAULT_UI_HOST = "127.0.0.1"

# HTTP Status codes
HTTP_STATUS_OK = 200
HTTP_STATUS_BAD_REQUEST = 400
HTTP_STATUS_UNAUTHORIZED = 401
HTTP_STATUS_FORBIDDEN = 403
HTTP_STATUS_NOT_FOUND = 404
HTTP_STATUS_TOO_MANY_REQUESTS = 429
HTTP_STATUS_INTERNAL_SERVER_ERROR = 500

LOG_PREVIEW_LIMIT = 80
