"""Detailed per-round JSONL logger for agent-bridge ping-pong runs."""

from datetime import datetime, timezone
import json
from pathlib import Path
import threading
from typing import Any, Callable, Dict, List, Optional, Union

from agent_bridge.constants import (
    CORRUPT_LOG_BACKUP_SUFFIX,
    CORRUPT_LOG_MARKER,
    DEFAULT_LOG_CONTENT_POLICY,
    LOG_CONTENT_POLICIES,
    SESSION_FILE_SUFFIX,
)
from agent_bridge.logging_setup import (
    get_logger,
    new_run_id,
    prune_old_logs,
    resolve_content_policy,
    resolve_log_dir,
    resolve_retention_days,
)
from agent_bridge.redaction import redact_command, redact_data, redact_text

_WRITE_LOCK = threading.Lock()

# Backward-compatible aliases for callers and tests of the original module.
_redact_secrets = redact_text
_redact_command = redact_command


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _round_kwargs(event: Any) -> Dict[str, Any]:
    return {
        "round_num": getattr(event, "round_idx", 0),
        "sender": getattr(event, "sender", ""),
        "receiver": getattr(event, "receiver", ""),
        "prompt": getattr(event, "sent_message", ""),
        "received": getattr(event, "received_message", ""),
        "duration_seconds": float(getattr(event, "duration_seconds", 0.0)),
        "exit_code": getattr(event, "exit_code", None),
        "stderr": getattr(event, "stderr", "") or "",
        "command": getattr(event, "command", None),
        "extra": getattr(event, "extra", None),
    }


def persist_round_event(
    logger: "PingPongJsonlLogger",
    event: Any,
    on_error: Optional[Callable[[Exception], None]] = None,
) -> Optional[Dict[str, Any]]:
    """Persists a loop event and reports failures instead of hiding them."""
    try:
        return logger.log_round(**_round_kwargs(event))
    except Exception as exc:
        get_logger("jsonl").error(
            "Failed to persist round %s: %s",
            getattr(event, "round_idx", 0),
            exc,
        )
        if on_error is not None:
            on_error(exc)
        return None


class PingPongJsonlLogger:
    """Appends structured per-round ping-pong events to a UTF-8 JSONL file."""

    def __init__(
        self,
        log_path: Union[str, Path],
        session_id: str,
        content_policy: Optional[str] = None,
    ):
        self.log_path = Path(log_path)
        self.session_id = session_id
        policy = (content_policy or resolve_content_policy()).strip().lower()
        self.content_policy = policy if policy in LOG_CONTENT_POLICIES else DEFAULT_LOG_CONTENT_POLICY
        self._recover_corrupt_file()
        prune_old_logs(self.log_path.parent, retention_days=resolve_retention_days())

    def _recover_corrupt_file(self) -> None:
        if not self.log_path.is_file() or self.log_path.stat().st_size == 0:
            return
        raw = self.log_path.read_text(encoding="utf-8", errors="replace")
        lines = raw.splitlines()
        damaged = not raw.endswith("\n")
        if not damaged:
            for line in lines:
                try:
                    json.loads(line)
                except (ValueError, TypeError):
                    damaged = True
                    break
        if not damaged:
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        backup = self.log_path.with_name(
            f"{self.log_path.name}{CORRUPT_LOG_MARKER}{stamp}{CORRUPT_LOG_BACKUP_SUFFIX}"
        )
        try:
            self.log_path.replace(backup)
            get_logger("jsonl").warning(
                "Damaged JSONL log moved to %s and recreated", backup
            )
        except OSError as exc:
            get_logger("jsonl").warning(
                "Could not back up damaged JSONL log %s: %s", self.log_path, exc
            )

    def _append(self, record: Dict[str, Any]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False) + "\n"
        with _WRITE_LOCK:
            with self.log_path.open("a", encoding="utf-8") as handle:
                handle.write(line)

    def log_event(
        self,
        event_type: str,
        data: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        record: Dict[str, Any] = {
            "timestamp": _utc_now(),
            "session_id": self.session_id,
            "event": event_type,
        }
        if data:
            record["data"] = redact_data(data)
        self._append(record)
        return record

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
        raw_prompt = prompt or ""
        raw_received = received or ""
        raw_stderr = stderr or ""
        if self.content_policy == "off":
            safe_prompt = ""
            safe_received = ""
            safe_stderr = ""
        elif self.content_policy == "full":
            safe_prompt = raw_prompt
            safe_received = raw_received
            safe_stderr = redact_text(raw_stderr)
        else:
            safe_prompt = redact_text(raw_prompt)
            safe_received = redact_text(raw_received)
            safe_stderr = redact_text(raw_stderr)
        safe_cmd = redact_command(command) if command is not None else []

        record: Dict[str, Any] = {
            "timestamp": _utc_now(),
            "session_id": self.session_id,
            "round": round_num,
            "sender": sender,
            "receiver": receiver,
            "prompt": safe_prompt,
            "received": safe_received,
            "duration_seconds": round(float(duration_seconds), 4),
            "char_count": len(raw_received),
            "exit_code": exit_code,
            "stderr": safe_stderr,
            "command": safe_cmd,
            "content_policy": self.content_policy,
        }
        if extra:
            record["extra"] = redact_data(extra)
        self._append(record)
        return record


def create_session_logger(
    log_dir: Optional[Union[str, Path]] = None,
    session_id: Optional[str] = None,
    content_policy: Optional[str] = None,
) -> PingPongJsonlLogger:
    """Creates a per-run JSONL logger with a unique session file."""
    base_dir = Path(log_dir) if log_dir is not None else resolve_log_dir()
    sid = session_id or new_run_id()
    return PingPongJsonlLogger(
        base_dir / f"{sid}{SESSION_FILE_SUFFIX}",
        session_id=sid,
        content_policy=content_policy,
    )
