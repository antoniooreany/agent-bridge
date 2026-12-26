import logging
from typing import Any, Iterable
from datetime import timezone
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
        log_path: Optional[str] = None,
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


    def _get_stream_cb(self):
        return getattr(self, "stream_cb", None) or getattr(self, "_stream_cb", None)

    def _get_api_keys(self) -> list[str]:
        if isinstance(getattr(self, "_api_keys", None), list) and self._api_keys:
            return list(self._api_keys)
        keys = getattr(self, "api_keys", None)
        if isinstance(keys, (list, tuple)) and keys:
            return [k for k in keys if k]
        single = getattr(self, "api_key", None)
        return [single] if single else []

    def _is_retryable_stream_error(self, exc: Exception) -> bool:
        msg = str(exc)
        return any(code in msg for code in ("429", "500", "502", "503", "504", "5xx"))

    def _append_jsonl_telemetry(self, payload: dict, secrets: tuple[str, ...] = ()) -> None:
        log_path = getattr(self, "_log_path", None)
        if not log_path:
            return
        try:
            log_path = Path(log_path)
            log_path.parent.mkdir(parents=True, exist_ok=True)
            line = json.dumps(payload, ensure_ascii=False, default=str)
            if "_redact_gemini_text" in globals():
                line = _redact_gemini_text(line, secrets)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except Exception as exc:
            logging.getLogger(__name__).warning("gemini_jsonl_write_failed: %s", exc)

    def start_streaming(self, prompt: str, run_id: str = "run-unknown") -> str:
        keys = self._get_api_keys()
        secrets = tuple(keys)
        cb = self._get_stream_cb()
        logger = logging.getLogger(__name__)

        chunks_out: list[str] = []
        chunk_index = 0
        max_attempts = max(len(keys) * 2, 3)
        last_exc: Exception | None = None

        for attempt in range(max_attempts):
            key_index = attempt % len(keys) if keys else 0
            current_key = keys[key_index] if keys else ""
            try:
                if hasattr(self, "_open_stream_for_key"):
                    raw_iter = self._open_stream_for_key(current_key, prompt)
                elif hasattr(self, "_iter_raw_stream"):
                    raw_iter = self._iter_raw_stream(prompt)
                else:
                    raise AttributeError("GeminiClient has no stream iterator")

                for raw_chunk in raw_iter:
                    text = str(raw_chunk)
                    safe_chunk = _redact_gemini_text(text, secrets) if "_redact_gemini_text" in globals() else text
                    chunks_out.append(safe_chunk)
                    meta = {
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "run_id": run_id,
                        "chunk_index": chunk_index,
                        "key_index": key_index,
                    }
                    chunk_index += 1
                    if callable(cb):
                        cb(safe_chunk, meta)

                joined = "".join(chunks_out)
                self._append_jsonl_telemetry(
                    {
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                        "run_id": run_id,
                        "event": "stream_completed",
                        "prompt": _redact_gemini_text(prompt, secrets) if "_redact_gemini_text" in globals() else prompt,
                        "output": joined,
                    },
                    secrets=secrets,
                )
                return joined
            except Exception as exc:
                last_exc = exc
                if not self._is_retryable_stream_error(exc) or attempt == max_attempts - 1:
                    logger.error("gemini_stream_failed run_id=%s key_index=%s err=%s", run_id, key_index, exc)
                    raise
                backoff_s = round(0.1 * (2 ** min(attempt, 4)), 3)
                retry_meta = {
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    "run_id": run_id,
                    "event": "provider_retry",
                    "attempt": attempt,
                    "key_index": key_index,
                    "backoff_s": backoff_s,
                }
                logger.info("provider_retry run_id=%s key_index=%s backoff_s=%s", run_id, key_index, backoff_s)
                if callable(cb):
                    cb("", retry_meta)
                time.sleep(backoff_s)

        if last_exc is not None:
            raise last_exc
        return ""



import json as _json
import logging as _logging
import time as _time
from datetime import datetime as _datetime, timezone as _timezone
from pathlib import Path as _Path
from typing import Any as _Any, Callable as _Callable, Iterable as _Iterable

_REDACTION_PATTERNS = (
    re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._\-]+"),
    re.compile(r"(?i)\b(api[-_]?key|token|secret|password|passwd)\s*[:=]\s*[^\s,;]+"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]+\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]+\b"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{10,}\b"),
    re.compile(r"\bxai-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\bpplx-[A-Za-z0-9_-]{8,}\b"),
    re.compile(r"\bgsk_[A-Za-z0-9_-]{8,}\b"),
)

def _redact_gemini_text(text: str, extra_secrets: _Iterable[str] = ()) -> str:
    out = str(text)
    for secret in extra_secrets:
        if secret:
            out = out.replace(secret, "[REDACTED]")
    for pat in _REDACTION_PATTERNS:
        if pat.groups:
            out = pat.sub(r"\1[REDACTED]", out)
        else:
            out = pat.sub("[REDACTED]", out)
    return out

    def _configure_stream_telemetry(
        self,
        api_keys: _Iterable[str] | None = None,
        stream_cb: _Callable[[str, dict[str, _Any]], None] | None = None,
        log_path: str | _Path | None = None,
    ) -> None:
        existing_keys = getattr(self, "api_keys", None)
        if api_keys is not None:
            self._api_keys = [k for k in api_keys if k]
        elif isinstance(existing_keys, (list, tuple)):
            self._api_keys = [k for k in existing_keys if k]
        else:
            single = getattr(self, "api_key", None)
            self._api_keys = [single] if single else []
        if stream_cb is not None or not hasattr(self, "stream_cb"):
            self.stream_cb = stream_cb
            self._stream_cb = stream_cb
        self._log_path = _Path(log_path) if log_path is not None else None
        self._stream_logger = _logging.getLogger(__name__)

    def _is_retryable_stream_error(self, exc: Exception) -> bool:
        msg = str(exc)
        return any(code in msg for code in ("429", "500", "502", "503", "504", "5xx"))

    def _emit_stream_meta(self, meta: dict[str, _Any], secrets: _Iterable[str] = ()) -> None:
        cb = getattr(self, "stream_cb", None) or getattr(self, "_stream_cb", None)
        if callable(cb):
            safe_meta = {
                k: (_redact_gemini_text(v, secrets) if isinstance(v, str) else v)
                for k, v in meta.items()
            }
            cb("", safe_meta)

    def _append_jsonl_telemetry(self, payload: dict[str, _Any], secrets: _Iterable[str] = ()) -> None:
        log_path = getattr(self, "_log_path", None)
        if not log_path:
            return
        try:
            log_path.parent.mkdir(parents=True, exist_ok=True)
            serialized = _json.dumps(payload, ensure_ascii=False, default=str)
            safe_line = _redact_gemini_text(serialized, secrets)
            with log_path.open("a", encoding="utf-8") as fh:
                fh.write(safe_line + "\n")
        except Exception as exc:
            getattr(self, "_stream_logger", _logging.getLogger(__name__)).warning(
                "gemini_jsonl_write_failed: %s",
                _redact_gemini_text(str(exc), secrets),
            )

    def start_streaming(self, prompt: str, run_id: str = "run-unknown") -> str:
        keys = list(getattr(self, "_api_keys", []) or [])
        secrets = tuple(keys)
        cb = getattr(self, "stream_cb", None) or getattr(self, "_stream_cb", None)
        logger = getattr(self, "_stream_logger", _logging.getLogger(__name__))

        chunks_out: list[str] = []
        chunk_index = 0
        max_attempts = max(len(keys) * 2, 3)
        last_exc: Exception | None = None

        for attempt in range(max_attempts):
            key_index = attempt % len(keys) if keys else 0
            current_key = keys[key_index] if keys else ""
            try:
                if hasattr(self, "_open_stream_for_key"):
                    raw_iter = self._open_stream_for_key(current_key, prompt)
                elif hasattr(self, "_iter_raw_stream"):
                    raw_iter = self._iter_raw_stream(prompt)
                else:
                    raise AttributeError("GeminiClient has no stream iterator")

                for raw_chunk in raw_iter:
                    text = str(raw_chunk)
                    safe_chunk = _redact_gemini_text(text, secrets)
                    chunks_out.append(safe_chunk)
                    meta = {
                        "timestamp_utc": _datetime.now(_timezone.utc).isoformat(),
                        "run_id": run_id,
                        "chunk_index": chunk_index,
                        "key_index": key_index,
                    }
                    chunk_index += 1
                    if callable(cb):
                        cb(safe_chunk, meta)

                joined = "".join(chunks_out)
                self._append_jsonl_telemetry(
                    {
                        "timestamp_utc": _datetime.now(_timezone.utc).isoformat(),
                        "run_id": run_id,
                        "event": "stream_completed",
                        "prompt": _redact_gemini_text(prompt, secrets),
                        "output": joined,
                    },
                    secrets=secrets,
                )
                return joined
            except Exception as exc:
                last_exc = exc
                if not self._is_retryable_stream_error(exc) or attempt == max_attempts - 1:
                    logger.error(
                        "gemini_stream_failed run_id=%s key_index=%s err=%s",
                        run_id,
                        key_index,
                        _redact_gemini_text(str(exc), secrets),
                    )
                    raise
                backoff_s = round(0.1 * (2 ** min(attempt, 4)), 3)
                retry_meta = {
                    "timestamp_utc": _datetime.now(_timezone.utc).isoformat(),
                    "run_id": run_id,
                    "event": "provider_retry",
                    "attempt": attempt,
                    "key_index": key_index,
                    "backoff_s": backoff_s,
                    "error": _redact_gemini_text(str(exc), secrets),
                }
                logger.info(
                    "provider_retry run_id=%s key_index=%s backoff_s=%s",
                    run_id,
                    key_index,
                    backoff_s,
                )
                self._emit_stream_meta(retry_meta, secrets=secrets)
                _time.sleep(backoff_s)

        if last_exc is not None:
            raise last_exc
        return ""
