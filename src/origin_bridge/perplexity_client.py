"""Perplexity API Client Adapter."""

from typing import Any, Dict, Optional
import requests
from origin_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_PERPLEXITY_MODEL,
    HTTP_STATUS_FORBIDDEN,
    HTTP_STATUS_OK,
    HTTP_STATUS_UNAUTHORIZED,
    PERPLEXITY_API_URL,
)
from origin_bridge.exceptions import AdapterError


def _build_payload(message: str, model: str) -> Dict[str, Any]:
    """Constructs the request payload for the Perplexity Chat Completion API."""
    return {
        "model": model,
        "messages": [{"role": "user", "content": message}],
    }


def _validate_and_extract_content(response_data: Any) -> str:
    """Validates the structure of the JSON response and extracts the message content."""
    if not isinstance(response_data, dict):
        raise AdapterError("Perplexity API response is not a valid JSON dictionary.")

    choices = response_data.get("choices")
    if not isinstance(choices, list) or len(choices) == 0:
        raise AdapterError("Perplexity API response missing required fields: 'choices' list is empty or absent.")

    first_choice = choices[0]
    if not isinstance(first_choice, dict):
        raise AdapterError("Perplexity API response structure invalid: first choice is not a dictionary.")

    message_obj = first_choice.get("message")
    if not isinstance(message_obj, dict) or "content" not in message_obj:
        raise AdapterError("Perplexity API response missing required fields: 'message.content' was not found.")

    content = message_obj["content"]
    if not isinstance(content, str):
        raise AdapterError("Perplexity API response content is not a string.")

    return content


class PerplexityClient:
    """HTTP Client for sending prompts to Perplexity Chat Completions API."""

    def __init__(
        self,
        api_url: str = PERPLEXITY_API_URL,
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
        """Sends a message to Perplexity API and returns the extracted content string."""
        if not api_key:
            raise AdapterError("Perplexity API key cannot be empty.")

        chosen_model = model or DEFAULT_PERPLEXITY_MODEL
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
            raise AdapterError(f"Perplexity API request timed out: {exc}") from exc
        except requests.RequestException as exc:
            raise AdapterError(f"Perplexity API network communication error: {exc}") from exc

        if response.status_code in (HTTP_STATUS_UNAUTHORIZED, HTTP_STATUS_FORBIDDEN):
            raise AdapterError(
                f"Perplexity API Authentication failed (HTTP {response.status_code}): {response.text}"
            )

        if response.status_code != HTTP_STATUS_OK:
            raise AdapterError(
                f"Perplexity API error (HTTP {response.status_code}): {response.text}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise AdapterError(f"Perplexity API response could not be parsed as JSON: {exc}") from exc

        return _validate_and_extract_content(data)
