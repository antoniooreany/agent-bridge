"""Configuration loader for Agent Bridge with Multi-Key & Context support."""

import os
from dataclasses import dataclass, field
from typing import List, Optional
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_MAX_ROUNDS,
    DEFAULT_MOCK_MODEL,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
    DEFAULT_UI_HOST,
    DEFAULT_UI_PORT,
    OLLAMA_API_URL,
    PROVIDER_GEMINI,
    PROVIDER_MOCK,
    PROVIDER_OLLAMA,
    PROVIDER_OPENAI,
    SUPPORTED_PROVIDERS,
)
from agent_bridge.exceptions import ConfigError


@dataclass(frozen=True)
class BridgeConfig:
    """Immutable bridge configuration settings."""

    provider: str = PROVIDER_MOCK
    model: str = DEFAULT_MOCK_MODEL
    stop_word: str = DEFAULT_STOP_WORD
    max_rounds: int = DEFAULT_MAX_ROUNDS
    round_delay_seconds: float = DEFAULT_ROUND_DELAY_SECONDS
    timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS
    project_dir: Optional[str] = None

    # API Keys
    openai_api_key: Optional[str] = None
    gemini_api_keys: List[str] = field(default_factory=list)
    anthropic_api_key: Optional[str] = None
    perplexity_api_key: Optional[str] = None
    ollama_url: str = OLLAMA_API_URL

    # Web UI settings
    ui_host: str = DEFAULT_UI_HOST
    ui_port: int = DEFAULT_UI_PORT

    @property
    def api_key(self) -> str:
        """Legacy/convenience property for single API key access."""
        if self.provider == PROVIDER_OPENAI:
            return self.openai_api_key or ""
        if self.provider == PROVIDER_GEMINI and self.gemini_api_keys:
            return self.gemini_api_keys[0]
        return ""

    def get_effective_model(self) -> str:
        """Returns the configured model or the provider's default model."""
        if self.model and self.model != DEFAULT_MOCK_MODEL:
            return self.model
        if self.provider == PROVIDER_OPENAI:
            return DEFAULT_OPENAI_MODEL
        if self.provider == PROVIDER_GEMINI:
            from agent_bridge.constants import DEFAULT_GEMINI_MODEL
            return DEFAULT_GEMINI_MODEL
        if self.provider == PROVIDER_OLLAMA:
            return DEFAULT_OLLAMA_MODEL
        return DEFAULT_MOCK_MODEL

    @classmethod
    def load_from_env(cls) -> "BridgeConfig":
        """Loads and validates configuration from environment variables."""
        provider = os.environ.get("BRIDGE_PROVIDER", "").lower()

        openai_key = os.environ.get("OPENAI_API_KEY")

        # Collect Gemini keys from raw vars and numbered vars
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

        anthropic_key = os.environ.get("ANTHROPIC_API_KEY")
        perplexity_key = os.environ.get("PERPLEXITY_API_KEY")
        ollama_url = os.environ.get("OLLAMA_API_URL", OLLAMA_API_URL)
        project_dir = os.environ.get("BRIDGE_PROJECT_DIR") or os.getcwd()

        if not provider:
            if gemini_keys:
                provider = PROVIDER_GEMINI
            elif openai_key:
                provider = PROVIDER_OPENAI
            else:
                provider = PROVIDER_MOCK

        if provider not in SUPPORTED_PROVIDERS:
            raise ConfigError(
                f"Unsupported provider '{provider}'. Must be one of: {', '.join(SUPPORTED_PROVIDERS)}"
            )

        if provider == PROVIDER_OPENAI and not openai_key:
            raise ConfigError("Environment variable OPENAI_API_KEY is required for openai provider.")
        if provider == PROVIDER_GEMINI and not gemini_keys:
            raise ConfigError("Environment variable GEMINI_API_KEY or GEMINI_API_KEYS is required for gemini provider.")

        stop_word = os.environ.get("BRIDGE_STOP_WORD", DEFAULT_STOP_WORD)

        default_model = DEFAULT_MOCK_MODEL
        if provider == PROVIDER_OPENAI:
            default_model = DEFAULT_OPENAI_MODEL
        elif provider == PROVIDER_GEMINI:
            from agent_bridge.constants import DEFAULT_GEMINI_MODEL
            default_model = DEFAULT_GEMINI_MODEL
        elif provider == PROVIDER_OLLAMA:
            default_model = DEFAULT_OLLAMA_MODEL

        model = os.environ.get("BRIDGE_MODEL", default_model)

        max_rounds_str = os.environ.get("BRIDGE_MAX_ROUNDS")
        max_rounds = int(max_rounds_str) if max_rounds_str is not None else DEFAULT_MAX_ROUNDS

        delay_str = os.environ.get("BRIDGE_ROUND_DELAY_SECONDS")
        round_delay = float(delay_str) if delay_str is not None else DEFAULT_ROUND_DELAY_SECONDS

        timeout_str = os.environ.get("BRIDGE_TIMEOUT_SECONDS")
        timeout = float(timeout_str) if timeout_str is not None else DEFAULT_HTTP_TIMEOUT_SECONDS

        ui_port_str = os.environ.get("BRIDGE_UI_PORT")
        ui_port = int(ui_port_str) if ui_port_str is not None else DEFAULT_UI_PORT

        return cls(
            provider=provider,
            model=model,
            stop_word=stop_word,
            max_rounds=max_rounds,
            round_delay_seconds=round_delay,
            timeout_seconds=timeout,
            project_dir=project_dir,
            openai_api_key=openai_key,
            gemini_api_keys=gemini_keys,
            anthropic_api_key=anthropic_key,
            perplexity_api_key=perplexity_key,
            ollama_url=ollama_url,
            ui_port=ui_port,
        )
