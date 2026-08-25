"""OpenAI (ChatGPT) Client Adapter."""

from typing import Optional
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_OPENAI_MODEL,
    OPENAI_API_URL,
)
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class OpenAIClient:
    """Client for OpenAI Chat Completions API."""

    def __init__(
        self,
        api_url: str = OPENAI_API_URL,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        self._transport = OpenAICompatibleTransport(base_url=api_url, timeout_seconds=timeout_seconds)

    def send(
        self,
        message: str,
        api_key: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to OpenAI API and returns the extracted content string."""
        if not api_key:
            raise ProviderError("OpenAI API key cannot be empty.")

        chosen_model = model or DEFAULT_OPENAI_MODEL
        return self._transport.send(message=message, model=chosen_model, api_key=api_key)
