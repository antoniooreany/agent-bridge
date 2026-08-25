"""Ollama Local Inference Client Adapter."""

from typing import Optional
import requests
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_OLLAMA_MODEL,
    OLLAMA_OPENAI_COMPAT_URL,
)
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class OllamaClient:
    """Client for local Ollama daemon via OpenAI-compatible endpoint."""

    def __init__(
        self,
        api_url: str = OLLAMA_OPENAI_COMPAT_URL,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        self._api_url = api_url
        self._timeout_seconds = timeout_seconds
        self._transport = OpenAICompatibleTransport(base_url=api_url, timeout_seconds=timeout_seconds)

    def check_health(self) -> bool:
        """Verifies that the local Ollama daemon is reachable."""
        try:
            # Check base server
            base_url = self._api_url.rsplit("/v1", 1)[0]
            r = requests.get(base_url, timeout=3.0)
            return r.status_code == 200
        except Exception:
            return False

    def send(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to local Ollama daemon and returns response text."""
        chosen_model = model or DEFAULT_OLLAMA_MODEL
        try:
            return self._transport.send(message=message, model=chosen_model, api_key="ollama")
        except ProviderError as exc:
            if "Network error" in str(exc) or "timed out" in str(exc):
                raise ProviderError(
                    f"Could not connect to Ollama daemon at {self._api_url}. "
                    "Ensure Ollama is running (`ollama serve`) and the model is downloaded."
                ) from exc
            raise exc
