from pathlib import Path
"""Configuration loader for Agent Bridge with Multi-Key, Extended Providers, and CLI Pool."""

import os
from dataclasses import dataclass, field
from typing import List, Optional
from agent_bridge.constants import (
    DEFAULT_CLAUDE_MODEL,
    DEFAULT_DEEPSEEK_MODEL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROK_MODEL,
    DEFAULT_CLI_TIMEOUT_SECONDS,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_MAX_ROUNDS,
    DEFAULT_MISTRAL_MODEL,
    DEFAULT_MOCK_MODEL,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_OPENROUTER_MODEL,
    DEFAULT_PERPLEXITY_MODEL,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
    DEFAULT_UI_HOST,
    DEFAULT_UI_PORT,
    OLLAMA_API_URL,
    PROVIDER_CLAUDE,
    PROVIDER_DEEPSEEK,
    PROVIDER_GEMINI,
    PROVIDER_GROK,
    PROVIDER_MISTRAL,
    PROVIDER_MOCK,
    PROVIDER_OLLAMA,
    PROVIDER_OPENAI,
    PROVIDER_OPENROUTER,
    PROVIDER_PERPLEXITY,
    SUPPORTED_PROVIDERS,
)
from agent_bridge.exceptions import ConfigError


@dataclass(frozen=True)
class BridgeConfig:
    """Immutable bridge configuration settings."""

    # Side 1: Worker CLI Agent
    worker_cli: str = "antigravity"
    custom_cli_command: Optional[str] = None

    # Side 2: AI Reviewer / Provider
    provider: str = PROVIDER_MOCK
    model: str = DEFAULT_MOCK_MODEL
    stop_word: str = DEFAULT_STOP_WORD
    max_rounds: int = DEFAULT_MAX_ROUNDS
    round_delay_seconds: float = DEFAULT_ROUND_DELAY_SECONDS
    timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS
    cli_timeout_seconds: float = DEFAULT_CLI_TIMEOUT_SECONDS
    project_dir: Optional[str] = None

    # API Keys
    openai_api_key: Optional[str] = None
    gemini_api_keys: List[str] = field(default_factory=list)
    grok_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    openrouter_api_key: Optional[str] = None
    mistral_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    perplexity_api_key: Optional[str] = None
    ollama_url: str = OLLAMA_API_URL

    # Web UI settings
    ui_host: str = DEFAULT_UI_HOST
    ui_port: int = DEFAULT_UI_PORT

    @property
    def api_key(self) -> str:
        if self.provider == PROVIDER_OPENAI:
            return self.openai_api_key or ""
        if self.provider == PROVIDER_GEMINI and self.gemini_api_keys:
            return self.gemini_api_keys[0]
        if self.provider == PROVIDER_GROK:
            return self.grok_api_key or ""
        if self.provider == PROVIDER_DEEPSEEK:
            return self.deepseek_api_key or ""
        if self.provider == PROVIDER_OPENROUTER:
            return self.openrouter_api_key or ""
        if self.provider == PROVIDER_MISTRAL:
            return self.mistral_api_key or ""
        return ""

    def get_effective_model(self) -> str:
        if self.model and self.model != DEFAULT_MOCK_MODEL:
            return self.model
        gemini_default = os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
        defaults = {
            PROVIDER_OPENAI: os.environ.get("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL,
            PROVIDER_GEMINI: gemini_default,
            PROVIDER_GROK: os.environ.get("GROK_MODEL") or DEFAULT_GROK_MODEL,
            PROVIDER_DEEPSEEK: os.environ.get("DEEPSEEK_MODEL") or DEFAULT_DEEPSEEK_MODEL,
            PROVIDER_OPENROUTER: os.environ.get("OPENROUTER_MODEL") or DEFAULT_OPENROUTER_MODEL,
            PROVIDER_MISTRAL: os.environ.get("MISTRAL_MODEL") or DEFAULT_MISTRAL_MODEL,
            PROVIDER_OLLAMA: os.environ.get("OLLAMA_MODEL") or DEFAULT_OLLAMA_MODEL,
            PROVIDER_PERPLEXITY: os.environ.get("PERPLEXITY_MODEL") or DEFAULT_PERPLEXITY_MODEL,
            PROVIDER_CLAUDE: os.environ.get("CLAUDE_MODEL") or DEFAULT_CLAUDE_MODEL,
        }
        return defaults.get(self.provider, DEFAULT_MOCK_MODEL)

    @classmethod
    def load_from_env(cls) -> "BridgeConfig":
        worker_cli = os.environ.get("BRIDGE_WORKER_CLI", "antigravity").lower()
        custom_cli_command = os.environ.get("BRIDGE_CUSTOM_CLI_COMMAND")
        provider = os.environ.get("BRIDGE_PROVIDER", "").lower()

        openai_key = os.environ.get("OPENAI_API_KEY")

        # Gemini Keys
        gemini_keys: List[str] = []
        gemini_keys_raw = (
            os.environ.get("GEMINI_API_KEYS")
            or os.environ.get("GEMINI_API_KEY")
            or os.environ.get("GOOGLE_API_KEY")
        )
        if gemini_keys_raw:
            delimiters = [",", ";", chr(10), chr(13), " "]
            temp_list = [gemini_keys_raw]
            for delim in delimiters:
                new_list = []
                for item in temp_list:
                    new_list.extend(item.split(delim))
                temp_list = new_list
            gemini_keys.extend([k.strip() for k in temp_list if k.strip()])

        for idx in range(1, 10):
            k = os.environ.get(f"GEMINI_API_KEY_{idx}") or os.environ.get(f"GOOGLE_API_KEY_{idx}")
            if k and k.strip() and k.strip() not in gemini_keys:
                gemini_keys.append(k.strip())

        grok_key = os.environ.get("XAI_API_KEY") or os.environ.get("GROK_API_KEY")
        deepseek_key = os.environ.get("DEEPSEEK_API_KEY")
        openrouter_key = os.environ.get("OPENROUTER_API_KEY")
        mistral_key = os.environ.get("MISTRAL_API_KEY") or os.environ.get("CODESTRAL_API_KEY")
        anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
        perplexity_key = os.environ.get("PERPLEXITY_API_KEY")
        ollama_url = os.environ.get("OLLAMA_API_URL", OLLAMA_API_URL)
        project_dir = os.environ.get("BRIDGE_PROJECT_DIR")
        if not project_dir:
            try:
                from agent_bridge.constants import resolve_sibling_project_dir
                repo_root = Path(__file__).resolve().parents[2]
                sibling_name = os.environ.get("BRIDGE_SIBLING_PROJECT_NAME", "").strip()
                if sibling_name:
                    project_dir = str(resolve_sibling_project_dir(repo_root, sibling_name))
            except Exception:
                project_dir = None
        project_dir = project_dir or os.getcwd()

        if not provider:
            if gemini_keys:
                provider = PROVIDER_GEMINI
            elif openai_key:
                provider = PROVIDER_OPENAI
            elif grok_key:
                provider = PROVIDER_GROK
            elif deepseek_key:
                provider = PROVIDER_DEEPSEEK
            elif openrouter_key:
                provider = PROVIDER_OPENROUTER
            elif mistral_key:
                provider = PROVIDER_MISTRAL
            else:
                provider = PROVIDER_MOCK

        if provider not in SUPPORTED_PROVIDERS:
            raise ConfigError(
                f"Unsupported provider '{provider}'. Must be one of: {', '.join(SUPPORTED_PROVIDERS)}"
            )

        # Provider-specific key validations
        if provider == PROVIDER_OPENAI and not openai_key:
            raise ConfigError("Environment variable OPENAI_API_KEY is required for openai provider.")
        if provider == PROVIDER_GEMINI and not gemini_keys:
            raise ConfigError("Environment variable GEMINI_API_KEY or GEMINI_API_KEYS is required for gemini provider.")
        if provider == PROVIDER_GROK and not grok_key:
            raise ConfigError("Environment variable XAI_API_KEY or GROK_API_KEY is required for grok provider.")
        if provider == PROVIDER_DEEPSEEK and not deepseek_key:
            raise ConfigError("Environment variable DEEPSEEK_API_KEY is required for deepseek provider.")
        if provider == PROVIDER_OPENROUTER and not openrouter_key:
            raise ConfigError("Environment variable OPENROUTER_API_KEY is required for openrouter provider.")
        if provider == PROVIDER_MISTRAL and not mistral_key:
            raise ConfigError("Environment variable MISTRAL_API_KEY is required for mistral provider.")
        if provider in (PROVIDER_CLAUDE, "anthropic") and not anthropic_key:
            raise ConfigError("Environment variable ANTHROPIC_API_KEY is required for claude provider.")
        if provider == PROVIDER_PERPLEXITY and not perplexity_key:
            raise ConfigError("Environment variable PERPLEXITY_API_KEY is required for perplexity provider.")

        stop_word = os.environ.get("BRIDGE_STOP_WORD", DEFAULT_STOP_WORD)

        default_model = DEFAULT_MOCK_MODEL
        if provider == PROVIDER_OPENAI:
            default_model = os.environ.get("OPENAI_MODEL") or DEFAULT_OPENAI_MODEL
        elif provider == PROVIDER_GEMINI:
            default_model = os.environ.get("GEMINI_MODEL") or DEFAULT_GEMINI_MODEL
        elif provider == PROVIDER_GROK:
            default_model = os.environ.get("GROK_MODEL") or DEFAULT_GROK_MODEL
        elif provider == PROVIDER_DEEPSEEK:
            default_model = os.environ.get("DEEPSEEK_MODEL") or DEFAULT_DEEPSEEK_MODEL
        elif provider == PROVIDER_OPENROUTER:
            default_model = os.environ.get("OPENROUTER_MODEL") or DEFAULT_OPENROUTER_MODEL
        elif provider == PROVIDER_MISTRAL:
            default_model = os.environ.get("MISTRAL_MODEL") or DEFAULT_MISTRAL_MODEL
        elif provider == PROVIDER_OLLAMA:
            default_model = os.environ.get("OLLAMA_MODEL") or DEFAULT_OLLAMA_MODEL
        elif provider == PROVIDER_PERPLEXITY:
            default_model = os.environ.get("PERPLEXITY_MODEL") or DEFAULT_PERPLEXITY_MODEL
        elif provider in (PROVIDER_CLAUDE, "anthropic"):
            default_model = os.environ.get("CLAUDE_MODEL") or DEFAULT_CLAUDE_MODEL

        model = os.environ.get("BRIDGE_MODEL") or default_model

        max_rounds_str = os.environ.get("BRIDGE_MAX_ROUNDS")
        max_rounds = int(max_rounds_str) if max_rounds_str is not None else DEFAULT_MAX_ROUNDS

        delay_str = os.environ.get("BRIDGE_ROUND_DELAY_SECONDS")
        round_delay = float(delay_str) if delay_str is not None else DEFAULT_ROUND_DELAY_SECONDS

        cli_timeout_str = os.environ.get("BRIDGE_CLI_TIMEOUT_SECONDS")
        cli_timeout = float(cli_timeout_str) if cli_timeout_str is not None else DEFAULT_CLI_TIMEOUT_SECONDS

        timeout_str = os.environ.get("BRIDGE_TIMEOUT_SECONDS")
        timeout = float(timeout_str) if timeout_str is not None else DEFAULT_HTTP_TIMEOUT_SECONDS

        ui_port_str = os.environ.get("BRIDGE_UI_PORT")
        ui_port = int(ui_port_str) if ui_port_str is not None else DEFAULT_UI_PORT

        return cls(
            worker_cli=worker_cli,
            custom_cli_command=custom_cli_command,
            provider=provider,
            model=model,
            stop_word=stop_word,
            max_rounds=max_rounds,
            round_delay_seconds=round_delay,
            timeout_seconds=timeout,
            cli_timeout_seconds=cli_timeout,
            project_dir=project_dir,
            openai_api_key=openai_key,
            gemini_api_keys=gemini_keys,
            grok_api_key=grok_key,
            deepseek_api_key=deepseek_key,
            openrouter_api_key=openrouter_key,
            mistral_api_key=mistral_key,
            anthropic_api_key=anthropic_key,
            perplexity_api_key=perplexity_key,
            ollama_url=ollama_url,
            ui_port=ui_port,
        )
