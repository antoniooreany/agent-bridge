"""Ollama Local Inference Client Adapter."""

from typing import Any, Dict, Optional
import requests
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_OLLAMA_MODEL,
    HTTP_STATUS_OK,
    OLLAMA_API_URL,
)
from agent_bridge.exceptions import AdapterError


def _extract_content(response_data: Any) -> str:
    if not isinstance(response_data, dict):
        raise AdapterError("Ollama API response is not a valid JSON dictionary.")

    message_obj = response_data.get("message", {})
    content = message_obj.get("content")
    if not isinstance(content, str):
        raise AdapterError("Ollama API response missing 'message.content' string.")

    return content


class OllamaClient:
    """Client for local Ollama daemon (e.g. http://localhost:11434)."""

    def __init__(
        self,
        api_url: str = OLLAMA_API_URL,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        self._api_url = api_url
        self._timeout_seconds = timeout_seconds

    def send(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to local Ollama daemon and returns response text."""
        chosen_model = model or DEFAULT_OLLAMA_MODEL
        payload: Dict[str, Any] = {
            "model": chosen_model,
            "messages": [{"role": "user", "content": message}],
            "stream": False,
        }

        try:
            response = requests.post(
                self._api_url,
                json=payload,
                timeout=self._timeout_seconds,
            )
        except requests.ConnectionError as exc:
            raise AdapterError(
                f"Could not connect to Ollama daemon at {self._api_url}. "
                "Ensure Ollama is running (`ollama serve`)."
            ) from exc
        except requests.Timeout as exc:
            raise AdapterError(f"Ollama request timed out: {exc}") from exc
        except requests.RequestException as exc:
            raise AdapterError(f"Ollama network communication error: {exc}") from exc

        if response.status_code != HTTP_STATUS_OK:
            raise AdapterError(
                f"Ollama error (HTTP {response.status_code}): {response.text}"
            )

        try:
            data = response.json()
        except Exception as exc:
            raise AdapterError(f"Ollama response could not be parsed as JSON: {exc}") from exc

        return _extract_content(data)
