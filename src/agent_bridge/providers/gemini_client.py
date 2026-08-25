"""Google Gemini Client Adapter with Multi-Key Rotation."""

from typing import Any, List, Optional
import requests
from agent_bridge.constants import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    GEMINI_API_BASE_URL,
    HTTP_STATUS_FORBIDDEN,
    HTTP_STATUS_OK,
    HTTP_STATUS_TOO_MANY_REQUESTS,
    HTTP_STATUS_UNAUTHORIZED,
)
from agent_bridge.exceptions import AdapterError


def _extract_content(response_data: Any) -> str:
    if not isinstance(response_data, dict):
        raise AdapterError("Gemini API response is not a valid JSON dictionary.")

    candidates = response_data.get("candidates")
    if not isinstance(candidates, list) or len(candidates) == 0:
        raise AdapterError("Gemini API response missing 'candidates' list.")

    first_cand = candidates[0]
    content_obj = first_cand.get("content", {})
    parts = content_obj.get("parts", [])
    if not isinstance(parts, list) or len(parts) == 0:
        raise AdapterError("Gemini API response missing 'parts' list in first candidate.")

    first_part = parts[0]
    text = first_part.get("text")
    if not isinstance(text, str):
        raise AdapterError("Gemini API response missing 'text' string in first part.")

    return text


class GeminiClient:
    """Client for Google Gemini API with multi-key rotation on 429 quota limits."""

    def __init__(
        self,
        api_keys: List[str],
        base_url: str = GEMINI_API_BASE_URL,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        if not api_keys:
            raise AdapterError("At least one Gemini API key must be provided.")
        self._api_keys = list(api_keys)
        self._current_key_idx = 0
        self._base_url = base_url
        self._timeout_seconds = timeout_seconds

    def send(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to Google Gemini API, rotating across keys upon 429 rate limits."""
        chosen_model = model or DEFAULT_GEMINI_MODEL
        payload = {
            "contents": [{"parts": [{"text": message}]}],
        }
        total_keys = len(self._api_keys)

        # Attempt with current key, rotating if 429 occurs
        for attempt in range(total_keys):
            active_key = self._api_keys[self._current_key_idx]
            url = f"{self._base_url}/{chosen_model}:generateContent?key={active_key}"

            try:
                response = requests.post(
                    url,
                    json=payload,
                    headers={"Content-Type": "application/json"},
                    timeout=self._timeout_seconds,
                )
            except requests.Timeout as exc:
                raise AdapterError(f"Gemini API request timed out: {exc}") from exc
            except requests.RequestException as exc:
                raise AdapterError(f"Gemini API network error: {exc}") from exc

            # If rate limited (429), rotate to next key and try again
            if response.status_code == HTTP_STATUS_TOO_MANY_REQUESTS:
                if total_keys > 1:
                    self._current_key_idx = (self._current_key_idx + 1) % total_keys
                    continue
                else:
                    raise AdapterError(
                        f"Gemini API Rate Limit reached (HTTP 429) on single key: {response.text}"
                    )

            if response.status_code in (HTTP_STATUS_UNAUTHORIZED, HTTP_STATUS_FORBIDDEN):
                raise AdapterError(
                    f"Gemini API Authentication failed (HTTP {response.status_code}): {response.text}"
                )

            if response.status_code != HTTP_STATUS_OK:
                raise AdapterError(
                    f"Gemini API error (HTTP {response.status_code}): {response.text}"
                )

            try:
                data = response.json()
            except Exception as exc:
                raise AdapterError(f"Gemini API response could not be parsed as JSON: {exc}") from exc

            return _extract_content(data)

        raise AdapterError(
            f"All {total_keys} Gemini API keys exhausted with HTTP 429 (Rate Limit)."
        )
