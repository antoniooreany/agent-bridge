"""Anthropic Claude Client Adapter."""

from typing import Any, Dict, Optional
import requests
from agent_bridge.constants import (
    CLAUDE_API_URL,
    CLAUDE_API_VERSION,
    DEFAULT_CLAUDE_MAX_TOKENS,
    DEFAULT_CLAUDE_MODEL,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    HTTP_STATUS_FORBIDDEN,
    HTTP_STATUS_OK,
    HTTP_STATUS_UNAUTHORIZED,
)
from agent_bridge.exceptions import AdapterError, ProviderError


def _extract_content(response_data: Any) -> str:
    if not isinstance(response_data, dict):
        raise AdapterError("Claude API response is not a valid JSON dictionary.")

    content_blocks = response_data.get("content")
    if not isinstance(content_blocks, list) or len(content_blocks) == 0:
        raise AdapterError("Claude API response missing 'content' list.")

    for block in content_blocks:
        if isinstance(block, dict) and block.get("type") == "text" and "text" in block:
            return block["text"]

    raise AdapterError("Claude API response missing text block in 'content'.")


class ClaudeClient:
    """Client for Anthropic Messages API."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        api_url: str = CLAUDE_API_URL,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        self.api_key = api_key
        self.model = model or DEFAULT_CLAUDE_MODEL
        self._api_url = api_url
        self._timeout_seconds = timeout_seconds

    def send(
        self,
        message: str,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to Claude API and returns the extracted content string."""
        effective_key = api_key or self.api_key
        if not effective_key:
            raise AdapterError("Anthropic API key cannot be empty.")

        chosen_model = model or self.model or DEFAULT_CLAUDE_MODEL
        headers = {
            "x-api-key": effective_key,
            "anthropic-version": CLAUDE_API_VERSION,
            "Content-Type": "application/json",
        }
        payload: Dict[str, Any] = {
            "model": chosen_model,
            "max_tokens": DEFAULT_CLAUDE_MAX_TOKENS,
            "messages": [{"role": "user", "content": message}],
        }

        try:
            response = requests.post(
                self._api_url,
                headers=headers,
                json=payload,
                timeout=self._timeout_seconds,
            )
        except requests.Timeout as exc:
            raise AdapterError(f"Claude API request timed out: {exc}") from exc
        except requests.RequestException as exc:
            raise AdapterError(f"Claude API network communication error: {exc}") from exc

        if response.status_code in (HTTP_STATUS_UNAUTHORIZED, HTTP_STATUS_FORBIDDEN):
            raise AdapterError(
                f"Claude API Authentication failed (HTTP {response.status_code}): {response.text}"
            )

        if response.status_code != HTTP_STATUS_OK:
            raise AdapterError(
                f"Claude API error (HTTP {response.status_code}): {response.text}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise AdapterError(f"Claude API response could not be parsed as JSON: {exc}") from exc

        return _extract_content(data)
