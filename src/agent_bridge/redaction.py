"""Central secret redaction for logs, telemetry, and commands."""

import re
from typing import Any, Dict, Iterable, List, Optional

REDACTED = "[REDACTED]"

_TOKEN_RE = re.compile(
    r"\b(?:sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{10,}"
    r"|gh[pousr]_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+"
    r"|xai-[A-Za-z0-9_-]{8,}|pplx-[A-Za-z0-9_-]{8,}|gsk_[A-Za-z0-9_-]{8,})\b"
)
_BEARER_RE = re.compile(r"(?i)\b(bearer\s+)[A-Za-z0-9._-]+")
_INLINE_SECRET_RE = re.compile(
    r"(?i)\b(token|api[-_]?key|auth|secret|password|passwd)\s*([:=])\s*([^\s\"']+)"
)

# --- command redaction helper ---
_SECRET_FLAG_NAMES = {
    "--token",
    "--api-key",
    "--apikey",
    "--auth-token",
    "--access-token",
    "--secret",
    "--password",
    "--passwd",
}


def redact_text(text: str) -> str:
    """Masks known secret formats in free text."""
    if not text:
        return text
    redacted = _TOKEN_RE.sub(REDACTED, str(text))
    redacted = _BEARER_RE.sub(rf"\1{REDACTED}", redacted)
    redacted = _INLINE_SECRET_RE.sub(rf"\1\2{REDACTED}", redacted)
    return redacted


def redact_command(command: Optional[Iterable[Any]]) -> Optional[List[str]]:
    """Masks secret flags and values in an argument vector."""
    if command is None:
        return None
    redacted: List[str] = []
    redact_next = False
    for arg in command:
        text = str(arg)
        if redact_next:
            redacted.append(REDACTED)
            redact_next = False
            continue
        lowered = text.lower()
        if lowered in _SECRET_FLAG_NAMES:
            redacted.append(text)
            redact_next = True
            continue
        matched_prefix = False
        for flag in _SECRET_FLAG_NAMES:
            prefix = f"{flag}="
            if lowered.startswith(prefix):
                redacted.append(f"{text[:len(prefix)]}{REDACTED}")
                matched_prefix = True
                break
        if matched_prefix:
            continue
        redacted.append(redact_text(text))
    return redacted


def redact_data(value: Any) -> Any:
    """Recursively masks secrets in nested JSON-like payloads."""
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, dict):
        return {key: redact_data(item) for key, item in value.items()}
    if isinstance(value, list):
        return [redact_data(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_data(item) for item in value)
    return value

_EXTRA_SK_PROJ_RE = re.compile(r"sk-(?:proj-|live-)?[A-Za-z0-9_-]{8,}")
