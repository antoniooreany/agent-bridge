"""Providers package for Agent Bridge."""

from agent_bridge.providers.base import ProviderClientProtocol
from agent_bridge.providers.factory import ProviderFactory
from agent_bridge.providers.gemini_client import GeminiClient
from agent_bridge.providers.mock_client import MockClient
from agent_bridge.providers.ollama_client import OllamaClient
from agent_bridge.providers.openai_client import OpenAIClient
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport

__all__ = [
    "GeminiClient",
    "MockClient",
    "OllamaClient",
    "OpenAIClient",
    "OpenAICompatibleTransport",
    "ProviderClientProtocol",
    "ProviderFactory",
]
