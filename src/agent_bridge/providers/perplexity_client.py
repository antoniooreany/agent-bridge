"""Perplexity AI Provider Client Adapter."""

from typing import Optional
from agent_bridge.constants import DEFAULT_PERPLEXITY_MODEL, PERPLEXITY_API_URL
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class PerplexityClient:
    """Client for Perplexity AI API using OpenAI-compatible transport."""

    def __init__(
        self,
        api_key: str,
        model: str = DEFAULT_PERPLEXITY_MODEL,
        endpoint_url: str = PERPLEXITY_API_URL,
        timeout_seconds: float = 60.0,
        transport: Optional[OpenAICompatibleTransport] = None,
    ):
        self.api_key = api_key
        self.model = model or DEFAULT_PERPLEXITY_MODEL
        self.transport = transport or OpenAICompatibleTransport(
            endpoint_url=endpoint_url,
            timeout_seconds=timeout_seconds,
            provider_label="Perplexity AI",
        )

    def send(self, message: str) -> str:
        """Sends prompt to Perplexity and returns generated text response."""
        return self.transport.send_chat(
            api_key=self.api_key,
            model=self.model,
            message=message,
        )
