"""Provider Factory for instantiating AI backend adapters."""

from typing import Any, Callable, Optional
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_CLAUDE_MODEL,
    DEFAULT_DEEPSEEK_MODEL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROK_MODEL,
    DEFAULT_MISTRAL_MODEL,
    DEFAULT_MOCK_MODEL,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_OPENROUTER_MODEL,
    DEFAULT_PERPLEXITY_MODEL,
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
)
from agent_bridge.exceptions import ConfigError
from agent_bridge.providers.claude_client import ClaudeClient
from agent_bridge.providers.deepseek_client import DeepSeekClient
from agent_bridge.providers.gemini_client import GeminiClient
from agent_bridge.providers.grok_client import GrokClient
from agent_bridge.providers.mistral_client import MistralClient
from agent_bridge.providers.mock_client import MockClient
from agent_bridge.providers.ollama_client import OllamaClient
from agent_bridge.providers.openai_client import OpenAIClient
from agent_bridge.providers.openrouter_client import OpenRouterClient
from agent_bridge.providers.perplexity_client import PerplexityClient


class ProviderFactory:
    """Factory creating provider client instances from configuration."""

    @staticmethod
    def create(config: BridgeConfig, log_cb: Optional[Callable[[str], None]] = None, stream_cb=None) -> Any:
        provider = config.provider.lower()

        if provider == PROVIDER_MOCK:
            return MockClient(model=config.model or DEFAULT_MOCK_MODEL)

        if provider == PROVIDER_OPENAI:
            if not config.openai_api_key:
                raise ConfigError("OpenAI provider requires OPENAI_API_KEY environment variable.")
            return OpenAIClient(
                api_key=config.openai_api_key,
                model=config.model or DEFAULT_OPENAI_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        if provider == PROVIDER_GEMINI:
            if not config.gemini_api_keys:
                raise ConfigError("Gemini provider requires GEMINI_API_KEY or GEMINI_API_KEYS environment variable.")
            return GeminiClient(
                api_keys=config.gemini_api_keys,
                model=config.model or DEFAULT_GEMINI_MODEL,
                timeout_seconds=config.timeout_seconds,
                stream_cb=stream_cb if stream_cb is not None else log_cb,
            )

        if provider == PROVIDER_GROK:
            if not config.grok_api_key:
                raise ConfigError("Grok provider requires XAI_API_KEY or GROK_API_KEY environment variable.")
            return GrokClient(
                api_key=config.grok_api_key,
                model=config.model or DEFAULT_GROK_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        if provider == PROVIDER_DEEPSEEK:
            if not config.deepseek_api_key:
                raise ConfigError("DeepSeek provider requires DEEPSEEK_API_KEY environment variable.")
            return DeepSeekClient(
                api_key=config.deepseek_api_key,
                model=config.model or DEFAULT_DEEPSEEK_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        if provider == PROVIDER_OPENROUTER:
            if not config.openrouter_api_key:
                raise ConfigError("OpenRouter provider requires OPENROUTER_API_KEY environment variable.")
            return OpenRouterClient(
                api_key=config.openrouter_api_key,
                model=config.model or DEFAULT_OPENROUTER_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        if provider == PROVIDER_MISTRAL:
            if not config.mistral_api_key:
                raise ConfigError("Mistral provider requires MISTRAL_API_KEY environment variable.")
            return MistralClient(
                api_key=config.mistral_api_key,
                model=config.model or DEFAULT_MISTRAL_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        if provider == PROVIDER_OLLAMA:
            return OllamaClient(
                model=config.model or DEFAULT_OLLAMA_MODEL,
                endpoint_url=config.ollama_url,
                timeout_seconds=config.timeout_seconds,
            )

        if provider == PROVIDER_PERPLEXITY:
            if not config.perplexity_api_key:
                raise ConfigError("Perplexity provider requires PERPLEXITY_API_KEY environment variable.")
            return PerplexityClient(
                api_key=config.perplexity_api_key,
                model=config.model or DEFAULT_PERPLEXITY_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        if provider in (PROVIDER_CLAUDE, "anthropic"):
            if not config.anthropic_api_key:
                raise ConfigError("Claude provider requires ANTHROPIC_API_KEY environment variable.")
            return ClaudeClient(
                api_key=config.anthropic_api_key,
                model=config.model or DEFAULT_CLAUDE_MODEL,
                timeout_seconds=config.timeout_seconds,
            )

        raise ConfigError(f"Unsupported provider '{provider}'.")
