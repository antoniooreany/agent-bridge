"""Constants, default parameters, and verified models catalog for Agent Bridge."""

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

# Verified & Guaranteed Model Catalog per Provider
PROVIDER_MODELS_CATALOG = {
    PROVIDER_GEMINI: [
        {"id": "gemini-3.1-pro-preview", "name": "Gemini 3.1 Pro Preview (Latest & Recommended)"},
        {"id": "gemini-3-flash-preview", "name": "Gemini 3 Flash Preview (High Speed)"},
        {"id": "gemini-2.5-flash", "name": "Gemini 2.5 Flash (Fast & Stable)"},
        {"id": "gemini-1.5-pro", "name": "Gemini 1.5 Pro (2M Context Window)"},
        {"id": "gemini-1.5-flash", "name": "Gemini 1.5 Flash (Lightweight)"},
    ],
    PROVIDER_OPENAI: [
        {"id": "gpt-4o", "name": "GPT-4o (Flagship Omni)"},
        {"id": "gpt-4o-mini", "name": "GPT-4o Mini (Fast & Cost-Efficient)"},
        {"id": "o1", "name": "o1 (Deep Reasoning & Complex Math)"},
        {"id": "o3-mini", "name": "o3-mini (High-Speed Reasoning)"},
    ],
    PROVIDER_GROK: [
        {"id": "grok-2-latest", "name": "Grok 2 Latest (Flagship xAI)"},
        {"id": "grok-2", "name": "Grok 2 (Standard)"},
        {"id": "grok-beta", "name": "Grok Beta"},
        {"id": "grok-vision-beta", "name": "Grok Vision Beta"},
    ],
    PROVIDER_DEEPSEEK: [
        {"id": "deepseek-chat", "name": "DeepSeek-V3 (Chat & Coding)"},
        {"id": "deepseek-reasoner", "name": "DeepSeek-R1 (Deep Thought / CoT)"},
    ],
    PROVIDER_OPENROUTER: [
        {"id": "anthropic/claude-3.7-sonnet", "name": "Claude 3.7 Sonnet (Hybrid Reasoning)"},
        {"id": "anthropic/claude-3.5-sonnet", "name": "Claude 3.5 Sonnet (v2)"},
        {"id": "deepseek/deepseek-r1", "name": "DeepSeek R1 (via OpenRouter)"},
        {"id": "meta-llama/llama-3.3-70b-instruct", "name": "Llama 3.3 70B Instruct"},
        {"id": "google/gemini-2.5-flash", "name": "Gemini 2.5 Flash (via OpenRouter)"},
    ],
    PROVIDER_MISTRAL: [
        {"id": "codestral-latest", "name": "Codestral Latest (Code Specialization)"},
        {"id": "mistral-large-latest", "name": "Mistral Large 2 (Flagship)"},
        {"id": "mistral-small-latest", "name": "Mistral Small (Fast)"},
    ],
    PROVIDER_CLAUDE: [
        {"id": "claude-3-7-sonnet-20250219", "name": "Claude 3.7 Sonnet (Latest)"},
        {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet v2"},
        {"id": "claude-3-5-haiku-20241022", "name": "Claude 3.5 Haiku"},
    ],
    PROVIDER_PERPLEXITY: [
        {"id": "sonar-pro", "name": "Sonar Pro (Search & Reasoning)"},
        {"id": "sonar", "name": "Sonar (Fast Search)"},
        {"id": "sonar-reasoning-pro", "name": "Sonar Reasoning Pro"},
    ],
    PROVIDER_OLLAMA: [
        {"id": "qwen2.5-coder", "name": "Qwen 2.5 Coder (Recommended for Code)"},
        {"id": "llama3.3", "name": "Llama 3.3 (General Purpose)"},
        {"id": "deepseek-r1", "name": "DeepSeek R1 (Local Reasoning)"},
    ],
    PROVIDER_MOCK: [
        {"id": "mock-agent-v1", "name": "Mock Agent v1 (Offline Simulation)"},
    ],
}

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
DEFAULT_CLI_TIMEOUT_SECONDS = 60.0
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

# Logging and Telemetry Defaults
DEFAULT_LOG_LEVEL = "WARNING"
FILE_LOG_LEVEL = "INFO"
DEFAULT_LOG_LEVEL_VALUE = 30
LOG_LEVEL_ENV = "BRIDGE_LOG_LEVEL"
LOG_DIR_ENV = "BRIDGE_LOG_DIR"
LOG_RETENTION_DAYS_ENV = "BRIDGE_LOG_RETENTION_DAYS"
LOG_PROMPT_CONTENT_ENV = "BRIDGE_LOG_PROMPT_CONTENT"
DEFAULT_LOG_DIR_NAME = ".agent-bridge"
DEFAULT_LOG_SUBDIR_NAME = "logs"
DEFAULT_LOG_FILE_NAME = "agent_bridge.log"
DEFAULT_PTY_TRANSCRIPT_NAME = "pty_transcript.log"
SESSION_FILE_SUFFIX = ".jsonl"
LOG_FILE_SUFFIX = ".log"
CORRUPT_LOG_MARKER = ".corrupt-"
CORRUPT_LOG_BACKUP_SUFFIX = ".bak"
DEFAULT_LOG_RETENTION_DAYS = 7
DEFAULT_LOG_CONTENT_POLICY = "redacted"
LOG_CONTENT_POLICIES = ("off", "redacted", "full")
LOG_FILE_MAX_BYTES = 5 * 1024 * 1024
LOG_FILE_BACKUP_COUNT = 3
MAX_UI_EVENTS = 5000
HEARTBEAT_INTERVAL_SECONDS = 3.0
HEARTBEAT_LOG_INTERVAL_SECONDS = 15.0
HTTP_STATUS_SERVER_ERROR = 500


def resolve_sibling_project_dir(repo_root, name: str):
    """Resolve a default project directory as a sibling outside repo_root."""
    from pathlib import Path
    root_path = Path(repo_root).resolve()
    clean_name = Path(name or "workspace").name
    return root_path.parent / clean_name
