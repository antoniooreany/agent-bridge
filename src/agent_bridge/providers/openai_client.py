"""OpenAI (ChatGPT) Client Adapter."""

from typing import Any, Dict, Optional
import requests
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_OPENAI_MODEL,
    HTTP_STATUS_FORBIDDEN,
    HTTP_STATUS_OK,
    HTTP_STATUS_UNAUTHORIZED,
    OPENAI_API_URL,
)
from agent_bridge.exceptions import AdapterError


def _build_payload(message: str, model: str) -> Dict[str, Any]:
    return {
        "model": model,
        "messages": [{"role": "user", "content": message}],
    }


def _extract_content(response_data: Any) -> str:
    if not isinstance(response_data, dict):
        raise AdapterError("OpenAI API response is not a valid JSON dictionary.")

    choices = response_data.get("choices")
    if not isinstance(choices, list) or len(choices) == 0:
        raise AdapterError("OpenAI API response missing required 'choices' list.")

    first_choice = choices[0]
    message_obj = first_choice.get("message", {})
    content = message_obj.get("content")
    if not isinstance(content, str):
        raise AdapterError("OpenAI API response missing 'message.content' string.")

    return content


class OpenAIClient:
    """Client for OpenAI Chat Completions API."""

    def __init__(
        self,
        api_url: str = OPENAI_API_URL,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        self._api_url = api_url
        self._timeout_seconds = timeout_seconds

    def send(
        self,
        message: str,
        api_key: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to OpenAI API and returns the extracted content string."""
        if not api_key:
            raise AdapterError("OpenAI API key cannot be empty.")

        chosen_model = model or DEFAULT_OPENAI_MODEL
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = _build_payload(message, chosen_model)

        try:
            response = requests.post(
                self._api_url,
                headers=headers,
                json=payload,
                timeout=self._timeout_seconds,
            )
        except requests.Timeout as exc:
            raise AdapterError(f"OpenAI API request timed out: {exc}") from exc
        except requests.RequestException as exc:
            raise AdapterError(f"OpenAI API network communication error: {exc}") from exc

        if response.status_code in (HTTP_STATUS_UNAUTHORIZED, HTTP_STATUS_FORBIDDEN):
            raise AdapterError(
                f"OpenAI API Authentication failed (HTTP {response.status_code}): {response.text}"
            )

        if response.status_code != HTTP_STATUS_OK:
            raise AdapterError(
                f"OpenAI API error (HTTP {response.status_code}): {response.text}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise AdapterError(f"OpenAI API response could not be parsed as JSON: {exc}") from exc

        return _extract_content(data)
