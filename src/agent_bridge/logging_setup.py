"""Unified logging configuration, retention cleanup, and log throttling."""

import contextvars
import json
import logging
import logging.handlers
import os
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Union

from agent_bridge.constants import (
    DEFAULT_LOG_CONTENT_POLICY,
    DEFAULT_LOG_DIR_NAME,
    DEFAULT_LOG_FILE_NAME,
    DEFAULT_LOG_LEVEL,
    DEFAULT_LOG_LEVEL_VALUE,
    DEFAULT_LOG_RETENTION_DAYS,
    DEFAULT_LOG_SUBDIR_NAME,
    FILE_LOG_LEVEL,
    LOG_CONTENT_POLICIES,
    LOG_DIR_ENV,
    LOG_FILE_BACKUP_COUNT,
    LOG_FILE_MAX_BYTES,
    LOG_FILE_SUFFIX,
    LOG_LEVEL_ENV,
    LOG_PROMPT_CONTENT_ENV,
    LOG_RETENTION_DAYS_ENV,
    SESSION_FILE_SUFFIX,
)
from agent_bridge.redaction import redact_data, redact_text

LOGGER_NAMESPACE = "agent_bridge"
_RUN_ID: contextvars.ContextVar[str] = contextvars.ContextVar("agent_bridge_run_id", default="-")


def new_run_id() -> str:
    """Generates a unique, sortable run identifier."""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{uuid.uuid4().hex[:8]}"


def set_run_id(run_id: Optional[str]) -> None:
    _RUN_ID.set(run_id or "-")


def get_run_id() -> str:
    return _RUN_ID.get()


def resolve_log_level() -> int:
    raw = os.environ.get(LOG_LEVEL_ENV, "").strip().upper()
    if raw.isdigit():
        return int(raw)
    if raw and raw in logging.getLevelNamesMapping():
        return logging.getLevelNamesMapping()[raw]
    return getattr(logging, DEFAULT_LOG_LEVEL, DEFAULT_LOG_LEVEL_VALUE)


def resolve_log_dir() -> Path:
    override = os.environ.get(LOG_DIR_ENV, "").strip()
    if override:
        return Path(override)
    return Path.home() / DEFAULT_LOG_DIR_NAME / DEFAULT_LOG_SUBDIR_NAME


def resolve_retention_days() -> float:
    raw = os.environ.get(LOG_RETENTION_DAYS_ENV, "").strip()
    try:
        value = float(raw) if raw else float(DEFAULT_LOG_RETENTION_DAYS)
    except ValueError:
        return float(DEFAULT_LOG_RETENTION_DAYS)
    return value if value > 0 else float(DEFAULT_LOG_RETENTION_DAYS)


def resolve_content_policy() -> str:
    raw = os.environ.get(LOG_PROMPT_CONTENT_ENV, DEFAULT_LOG_CONTENT_POLICY).strip().lower()
    return raw if raw in LOG_CONTENT_POLICIES else DEFAULT_LOG_CONTENT_POLICY


class JsonFormatter(logging.Formatter):
    """Renders log records as single-line JSON with UTC timestamps and redaction."""

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "run_id": get_run_id(),
            "message": redact_text(record.getMessage()),
        }
        context = getattr(record, "context", None)
        if context:
            payload["context"] = redact_data(context)
        if record.exc_info:
            payload["exception"] = redact_text(self.formatException(record.exc_info))
        elif record.exc_text:
            payload["exception"] = redact_text(record.exc_text)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(
    run_id: Optional[str] = None,
    log_dir: Optional[Union[str, Path]] = None,
    console_level: Optional[Union[str, int]] = None,
    log_file: bool = True,
) -> Path:
    """Configures the agent_bridge logger namespace and returns the log directory."""
    if run_id is not None:
        set_run_id(run_id)
    target_dir = Path(log_dir) if log_dir is not None else resolve_log_dir()
    root = logging.getLogger(LOGGER_NAMESPACE)
    root.setLevel(logging.DEBUG)
    root.propagate = False
    for handler in list(root.handlers):
        root.removeHandler(handler)
        try:
            handler.close()
        except Exception:
            pass

    formatter = JsonFormatter()
    level = _parse_level(console_level) if console_level is not None else resolve_log_level()
    console_handler = logging.StreamHandler(sys.stderr)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root.addHandler(console_handler)

    if log_file:
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            file_handler = logging.handlers.RotatingFileHandler(
                target_dir / DEFAULT_LOG_FILE_NAME,
                maxBytes=LOG_FILE_MAX_BYTES,
                backupCount=LOG_FILE_BACKUP_COUNT,
                encoding="utf-8",
            )
            file_handler.setLevel(getattr(logging, FILE_LOG_LEVEL))
            file_handler.setFormatter(formatter)
            root.addHandler(file_handler)
        except OSError as exc:
            root.warning("File logging disabled: %s", exc)

    if log_file:
        prune_old_logs(target_dir)
    return target_dir


def _parse_level(value: Union[str, int]) -> int:
    if isinstance(value, int):
        return value
    name = str(value).strip().upper()
    if name.isdigit():
        return int(name)
    return logging.getLevelNamesMapping().get(name, DEFAULT_LOG_LEVEL_VALUE)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(f"{LOGGER_NAMESPACE}.{name}")


def prune_old_logs(
    log_dir: Union[str, Path],
    retention_days: Optional[float] = None,
    now: Optional[float] = None,
) -> List[Path]:
    """Deletes expired *.jsonl and *.log files from the log directory."""
    directory = Path(log_dir)
    if not directory.is_dir():
        return []
    days = resolve_retention_days() if retention_days is None else retention_days
    current = time.time() if now is None else now
    cutoff = current - days * 24 * 60 * 60
    removed: List[Path] = []
    for pattern in (f"*{SESSION_FILE_SUFFIX}", f"*{LOG_FILE_SUFFIX}"):
        for path in directory.glob(pattern):
            try:
                if not path.is_file() or path.stat().st_mtime >= cutoff:
                    continue
                path.unlink()
                removed.append(path)
            except OSError as exc:
                get_logger("retention").warning("Failed to prune %s: %s", path, exc)
    return removed


class LogThrottle:
    """Allows one emission per key per interval using a monotonic clock."""

    def __init__(
        self,
        interval_seconds: float,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._interval_seconds = interval_seconds
        self._clock = clock
        self._last_emitted: Dict[str, float] = {}

    def should_emit(self, key: str) -> bool:
        now = self._clock()
        last = self._last_emitted.get(key)
        if last is not None and (now - last) < self._interval_seconds:
            return False
        self._last_emitted[key] = now
        return True


def log_throttled(
    logger: logging.Logger,
    throttle: LogThrottle,
    key: str,
    level: int,
    message: str,
    *args: Any,
    **kwargs: Any,
) -> bool:
    if not throttle.should_emit(key):
        return False
    logger.log(level, message, *args, **kwargs)
    return True
