"""Provider Factory for instantiating AI clients as unified adapters."""

from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    PROVIDER_GEMINI,
    PROVIDER_MOCK,
    PROVIDER_OLLAMA,
    PROVIDER_OPENAI,
)
from agent_bridge.exceptions import ConfigError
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
                raise ConfigError("Environment variable OPENAI_API_KEY is required for openai provider.")
            client = OpenAIClient(timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, api_key=config.openai_api_key, model=effective_model)
            )

        if provider == PROVIDER_GEMINI:
            if not config.gemini_api_keys:
                raise ConfigError("Environment variable GEMINI_API_KEY or GEMINI_API_KEYS is required for gemini provider.")
            client = GeminiClient(api_keys=config.gemini_api_keys, timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, model=effective_model)
            )

        if provider == PROVIDER_OLLAMA:
            client = OllamaClient(timeout_seconds=config.timeout_seconds)
            return UnifiedProviderAdapter(
                lambda msg: client.send(msg, model=effective_model)
            )

        raise ConfigError(f"Unsupported provider in v1 scope: '{provider}'")
