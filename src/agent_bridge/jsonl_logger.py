"""Detailed per-round JSONL logger for agent-bridge ping-pong runs."""

from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional, Union

_SECRET_PATTERNS = (
    re.compile(r"(sk-[A-Za-z0-9_-]{8,})"),
    re.compile(r"(AIza[0-9A-Za-z_-]{10,})"),
    re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._-]+"),
)


def _redact_secrets(text: str) -> str:
    if not text:
        return text
    redacted = text
    for pat in _SECRET_PATTERNS:
        redacted = pat.sub(r"\1[REDACTED]" if "\1" in pat.pattern else "[REDACTED]", redacted)
    # Ensure Bearer prefix is preserved cleanly
    redacted = re.sub(r"(?i)bearer\s+\[REDACTED\]", "Bearer [REDACTED]", redacted)
    return redacted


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
_INLINE_SECRET_RE = re.compile(
    r"(?i)\b(token|api[-_]?key|auth|secret|password|passwd|bearer)\s*[:=]\s*([^\s]+)"
)
_KNOWN_TOKEN_RE = re.compile(
    r"\b(?:ghp_[A-Za-z0-9_]+|github_pat_[A-Za-z0-9_]+|sk-[A-Za-z0-9_-]{8,}|AIza[0-9A-Za-z_-]{10,})\b"
)

def _redact_command(command):
    if command is None:
        return None
    redacted = []
    redact_next = False
    for arg in command:
        text = str(arg)
        if redact_next:
            redacted.append("[REDACTED]")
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
                redacted.append(f"{text[:len(prefix)]}[REDACTED]")
                matched_prefix = True
                break
        if matched_prefix:
            continue
        text = _INLINE_SECRET_RE.sub(r"\1=[REDACTED]", text)
        text = _redact_secrets(text)
        text = _KNOWN_TOKEN_RE.sub("[REDACTED]", text)
        redacted.append(text)
    return redacted


class PingPongJsonlLogger:
    """Appends structured per-round ping-pong events to a UTF-8 JSONL file."""

    def __init__(self, log_path: Union[str, Path], session_id: str):
        self.log_path = Path(log_path)
        self.session_id = session_id

    def log_round(
        self,
        round_num: int,
        sender: str,
        receiver: str,
        prompt: str,
        received: str,
        duration_seconds: float,
        exit_code: Optional[int] = None,
        stderr: str = "",
        command: Optional[List[str]] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        safe_prompt = _redact_secrets(prompt or "")
        safe_received = _redact_secrets(received or "")
        safe_stderr = _redact_secrets(stderr or "")
        safe_cmd = _redact_command(command) if command is not None else []

        record: Dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "session_id": self.session_id,
            "round": round_num,
            "sender": sender,
            "receiver": receiver,
            "prompt": safe_prompt,
            "received": safe_received,
            "duration_seconds": round(float(duration_seconds), 4),
            "char_count": len(received or ""),
            "exit_code": exit_code,
            "stderr": safe_stderr,
            "command": safe_cmd,
        }
        if extra:
            record["extra"] = extra

        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record
