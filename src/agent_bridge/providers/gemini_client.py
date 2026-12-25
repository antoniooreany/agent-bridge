"""Google Gemini Client Adapter with Multi-Key Rotation and Intelligent 429 Rate-Limit Retries."""

from datetime import datetime
import re
import time
from typing import Callable, List, Optional
from agent_bridge.constants import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    GEMINI_OPENAI_COMPAT_URL,
)
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


def extract_retry_delay_seconds(error_text: str, default_delay: float = 5.0) -> float:
    """Extracts suggested retry delay in seconds from error response body."""
    pattern = r'retry(?:\s+in|\s*delay[\"\':\s]+)?\s*([0-9]+(?:\.[0-9]+)?)s?'
    match = re.search(pattern, error_text, re.IGNORECASE)
    if match:
        try:
            val = float(match.group(1))
            return min(max(val, 1.0), 35.0)
        except ValueError:
            pass
    return default_delay


class GeminiClient:
    """Client for Google Gemini API with OpenAI-compatibility, multi-key rotation, and auto-retries."""

    def __init__(
        self,
        api_keys: List[str],
        model: str = DEFAULT_GEMINI_MODEL,
        base_url: str = GEMINI_OPENAI_COMPAT_URL,
        endpoint_url: Optional[str] = None,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
        max_retries: int = 3,
        stream_cb: Optional[Callable[[str], None]] = None,
    ):
        if not api_keys:
            raise ProviderError("At least one Gemini API key must be provided.")
        self._api_keys = list(api_keys)
        self.model = model or DEFAULT_GEMINI_MODEL
        self._current_key_idx = 0
        self._base_url = endpoint_url or base_url or GEMINI_OPENAI_COMPAT_URL
        self._timeout_seconds = timeout_seconds
        self._max_retries = max_retries
        self._stream_cb = stream_cb

    def _log(self, message: str):
        if self._stream_cb:
            ts = datetime.now().strftime("%H:%M:%S")
            self._stream_cb(f"[{ts}] {message}")

    def send(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to Google Gemini API, rotating across keys and auto-retrying on 429."""
        chosen_model = model or self.model or DEFAULT_GEMINI_MODEL
        total_keys = len(self._api_keys)
        transport = OpenAICompatibleTransport(
            endpoint_url=self._base_url,
            timeout_seconds=self._timeout_seconds,
            provider_label="Google Gemini",
        )

        last_error_msg = ""
        attempt = 0
        max_attempts = max(self._max_retries * total_keys, 3)

        while attempt < max_attempts:
            attempt += 1
            active_key = self._api_keys[self._current_key_idx]
            key_preview = f"...{active_key[-6:]}" if len(active_key) > 8 else "key"

            try:
                return transport.send_chat(
                    message=message,
                    model=chosen_model,
                    api_key=active_key,
                )
            except ProviderError as exc:
                err_str = str(exc)
                last_error_msg = err_str

                if (
                    "429" in err_str or "Quota exceeded" in err_str or "RESOURCE_EXHAUSTED" in err_str
                    or "HTTP 500" in err_str or "HTTP 502" in err_str or "HTTP 503" in err_str
                    or "HTTP 504" in err_str
                ):
                    delay = extract_retry_delay_seconds(err_str, default_delay=5.0)
                    now_ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    if total_keys > 1:
                        prev_idx = self._current_key_idx
                        self._current_key_idx = (self._current_key_idx + 1) % total_keys
                        self._log(
                            f"⚠️ Gemini Key #{prev_idx + 1} ({key_preview}) hit limit or server error (at {now_ts}). "
                            f"Rotating to Key #{self._current_key_idx + 1}..."
                        )
                        continue

                    # Single key case: wait and retry if within limits
                    if attempt < max_attempts:
                        self._log(
                            f"⏳ Gemini Rate limit or server error (at {now_ts}). "
                            f"Waiting {delay:.1f}s before retry (Attempt {attempt}/{max_attempts})..."
                        )
                        time.sleep(delay)
                        continue

                # Non-429 error, re-raise immediately
                raise exc

        raise ProviderError(
            f"Gemini API rate limit exceeded after {attempt} attempts. "
            f"Recommendation: Switch model to 'gemini-3-flash-preview' or 'gemini-2.5-flash' for higher RPM, "
            f"or configure all 4 API keys via GEMINI_API_KEYS for auto-rotation. Details: {last_error_msg}"
        )
