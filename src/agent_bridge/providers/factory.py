"""Provider Factory for instantiating AI clients as unified adapters."""

from typing import Any
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    PROVIDER_CLAUDE,
    PROVIDER_GEMINI,
    PROVIDER_MOCK,
    PROVIDER_OLLAMA,
    PROVIDER_OPENAI,
    PROVIDER_PERPLEXITY,
)
from agent_bridge.exceptions import ConfigError
from agent_bridge.perplexity_client import PerplexityClient
from agent_bridge.providers.claude_client import ClaudeClient
from agent_bridge.providers.gemini_client import GeminiClient
from agent_bridge.providers.mock_client import MockClient
from agent_bridge.providers.ollama_client import OllamaClient
from agent_bridge.providers.openai_client import OpenAIClient


class UnifiedProviderAdapter:
    """Wraps any provider client to expose a simple send(message) interface."""

    def __init__(self, send_func):
        self._send_func = send_func

    def send(self, message: str) -> str:
        return self._send_func(message)


class ProviderFactory:
    """Factory for creating unified provider adapters based on configuration."""

    @staticmethod
    def create(config: BridgeConfig) -> UnifiedProviderAdapter:
        provider = config.provider.lower()
        effective_model = config.get_effective_model()

        if provider == PROVIDER_MOCK:
            client = MockClient(stop_word=config.stop_word, model=effective_model)
            return UnifiedProviderAdapter(lambda msg: client.send(msg))

        if provider == PROVIDER_OPENAI:
            if not config.openai_api_key:
                raise ConfigError("OpenAI API key is missing.")
            client = OpenAIClient(timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, api_key=config.openai_api_key, model=effective_model)
            )

        if provider == PROVIDER_GEMINI:
            if not config.gemini_api_keys:
                raise ConfigError("Gemini API keys are missing.")
            client = GeminiClient(api_keys=config.gemini_api_keys, timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, model=effective_model)
            )

        if provider == PROVIDER_OLLAMA:
            client = OllamaClient(api_url=config.ollama_url, timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, model=effective_model)
            )

        if provider == PROVIDER_CLAUDE:
            if not config.anthropic_api_key:
                raise ConfigError("Anthropic API key is missing.")
            client = ClaudeClient(timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, api_key=config.anthropic_api_key, model=effective_model)
            )

        if provider == PROVIDER_PERPLEXITY:
            if not config.perplexity_api_key:
                raise ConfigError("Perplexity API key is missing.")
            client = PerplexityClient(timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, api_key=config.perplexity_api_key, model=effective_model)
            )

        raise ConfigError(f"Unsupported provider: {provider}")
