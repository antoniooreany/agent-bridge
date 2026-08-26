"""Reusable OpenAI-Compatible HTTP Transport."""

from typing import Any, Dict, Optional
import requests
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    HTTP_STATUS_FORBIDDEN,
    HTTP_STATUS_OK,
    HTTP_STATUS_TOO_MANY_REQUESTS,
    HTTP_STATUS_UNAUTHORIZED,
)
from agent_bridge.exceptions import ProviderError


def extract_chat_completion_content(response_data: Any) -> str:
    """Extracts text content from a standard OpenAI-compatible choices response."""
    if not isinstance(response_data, dict):
        raise ProviderError("Response is not a valid JSON dictionary.")

    choices = response_data.get("choices")
    if not isinstance(choices, list) or len(choices) == 0:
        raise ProviderError("Response missing required 'choices' list.")

    first_choice = choices[0]
    message_obj = first_choice.get("message", {})
    content = message_obj.get("content")
    if not isinstance(content, str):
        raise ProviderError("Response missing 'message.content' string.")

    return content


class OpenAICompatibleTransport:
    """Generic HTTP Transport for OpenAI-compatible chat completion APIs."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        endpoint_url: Optional[str] = None,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
        provider_label: str = "OpenAI-Compatible Provider",
    ):
        self._base_url = endpoint_url or base_url or ""
        self._timeout_seconds = timeout_seconds
        self._provider_label = provider_label

    def send(
        self,
        message: str,
        model: str,
        api_key: Optional[str] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> str:
        """Dispatches a chat completion request to the OpenAI-compatible endpoint."""
        headers = {"Content-Type": "application/json"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        if extra_headers:
            headers.update(extra_headers)

        payload = {
            "model": model,
            "messages": [{"role": "user", "content": message}],
        }

        try:
            response = requests.post(
                self._base_url,
                headers=headers,
                json=payload,
                timeout=self._timeout_seconds,
            )
        except requests.Timeout as exc:
            raise ProviderError(f"{self._provider_label} request timed out: {exc}") from exc
        except requests.RequestException as exc:
            raise ProviderError(f"Network error communicating with {self._provider_label}: {exc}") from exc

        if response.status_code == HTTP_STATUS_TOO_MANY_REQUESTS:
            raise ProviderError(f"{self._provider_label} Rate limit / Quota exceeded (HTTP 429): {response.text}")

        if response.status_code in (HTTP_STATUS_UNAUTHORIZED, HTTP_STATUS_FORBIDDEN):
            raise ProviderError(f"{self._provider_label} Authentication failed (HTTP {response.status_code}): {response.text}")

        if response.status_code != HTTP_STATUS_OK:
            raise ProviderError(f"{self._provider_label} error (HTTP {response.status_code}): {response.text}")

        try:
            data = response.json()
        except Exception as exc:
            raise ProviderError(f"{self._provider_label} response could not be parsed as JSON: {exc}") from exc

        return extract_chat_completion_content(data)

    def send_chat(
        self,
        api_key: Optional[str],
        model: str,
        message: str,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> str:
        """Alias for send() with (api_key, model, message) signature."""
        return self.send(
            message=message,
            model=model,
            api_key=api_key,
            extra_headers=extra_headers,
        )
