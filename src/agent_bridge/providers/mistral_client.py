"""Mistral AI / Codestral Provider Client Adapter."""

from typing import Optional
from agent_bridge.constants import DEFAULT_MISTRAL_MODEL, MISTRAL_API_URL
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class MistralClient:
    """Client for Mistral AI API using OpenAI-compatible transport."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_MISTRAL_MODEL,
        endpoint_url: str = MISTRAL_API_URL,
        timeout_seconds: float = 60.0,
        transport: Optional[OpenAICompatibleTransport] = None,
    ):
        self.api_key = api_key
        self.model = model or DEFAULT_MISTRAL_MODEL
        self.transport = transport or OpenAICompatibleTransport(
            endpoint_url=endpoint_url,
            timeout_seconds=timeout_seconds,
            provider_label="Mistral AI",
        )

    def send(self, message: str) -> str:
        """Sends prompt to Mistral AI and returns generated text response."""
        return self.transport.send_chat(
            api_key=self.api_key,
            model=self.model,
            message=message,
        )
