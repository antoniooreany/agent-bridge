"""OpenRouter Multi-Model Provider Client Adapter."""

from typing import Optional
from agent_bridge.constants import DEFAULT_OPENROUTER_MODEL, OPENROUTER_API_URL
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class OpenRouterClient:
    """Client for OpenRouter API offering access to Claude, Llama, Gemini, and GPT."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_OPENROUTER_MODEL,
        endpoint_url: str = OPENROUTER_API_URL,
        timeout_seconds: float = 60.0,
        transport: Optional[OpenAICompatibleTransport] = None,
    ):
        self.api_key = api_key
        self.model = model or DEFAULT_OPENROUTER_MODEL
        self.transport = transport or OpenAICompatibleTransport(
            endpoint_url=endpoint_url,
            timeout_seconds=timeout_seconds,
            provider_label="OpenRouter",
        )

    def send(self, message: str) -> str:
        """Sends prompt to OpenRouter and returns generated text response."""
        return self.transport.send_chat(
            api_key=self.api_key,
            model=self.model,
            message=message,
        )
