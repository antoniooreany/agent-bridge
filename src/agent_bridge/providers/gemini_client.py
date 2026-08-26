"""Google Gemini Client Adapter with Multi-Key Rotation."""

from typing import List, Optional
from agent_bridge.constants import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    GEMINI_OPENAI_COMPAT_URL,
)
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class GeminiClient:
    """Client for Google Gemini API with OpenAI-compatibility and multi-key rotation."""

    def __init__(
        self,
        api_keys: List[str],
        model: str = DEFAULT_GEMINI_MODEL,
        base_url: str = GEMINI_OPENAI_COMPAT_URL,
        endpoint_url: Optional[str] = None,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        if not api_keys:
            raise ProviderError("At least one Gemini API key must be provided.")
        self._api_keys = list(api_keys)
        self.model = model or DEFAULT_GEMINI_MODEL
        self._current_key_idx = 0
        self._base_url = endpoint_url or base_url or GEMINI_OPENAI_COMPAT_URL
        self._timeout_seconds = timeout_seconds

    def send(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to Google Gemini API, rotating across keys upon 429 rate limits."""
        chosen_model = model or self.model or DEFAULT_GEMINI_MODEL
        total_keys = len(self._api_keys)
        transport = OpenAICompatibleTransport(
            endpoint_url=self._base_url,
            timeout_seconds=self._timeout_seconds,
            provider_label="Google Gemini",
        )

        for _ in range(total_keys):
            active_key = self._api_keys[self._current_key_idx]
            try:
                return transport.send_chat(
                    message=message,
                    model=chosen_model,
                    api_key=active_key,
                )
            except ProviderError as exc:
                if "429" in str(exc) or "Quota exceeded" in str(exc) or "ResourceExhausted" in str(exc):
                    if total_keys > 1:
                        self._current_key_idx = (self._current_key_idx + 1) % total_keys
                        continue
                raise exc

        raise ProviderError(
            f"All {total_keys} Gemini API keys exhausted with HTTP 429 (Rate Limit)."
        )
