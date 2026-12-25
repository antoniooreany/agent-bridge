"""Tests for unified logging setup, retention cleanup, and throttling."""

import json
import logging
import os
from pathlib import Path

from agent_bridge.constants import (
    LOG_FILE_BACKUP_COUNT,
    LOG_FILE_MAX_BYTES,
)
from agent_bridge.logging_setup import (
    JsonFormatter,
    LogThrottle,
    configure_logging,
    get_logger,
    prune_old_logs,
    resolve_content_policy,
    resolve_log_level,
)


def _flush_agent_bridge_handlers():
    root = logging.getLogger("agent_bridge")
    for handler in root.handlers:
        handler.flush()


def test_configure_logging_writes_redacted_json_records(tmp_path):
    log_dir = configure_logging(run_id="run-abc", log_dir=tmp_path, console_level="ERROR")
    get_logger("unit").info("secret is sk-proj-abcdefgh12345678 here")
    _flush_agent_bridge_handlers()

    lines = (log_dir / "agent_bridge.log").read_text(encoding="utf-8").splitlines()
    assert lines
    record = json.loads(lines[-1])
    assert record["run_id"] == "run-abc"
    assert record["level"] == "INFO"
    assert record["logger"] == "agent_bridge.unit"
    assert "sk-proj-abcdefgh12345678" not in record["message"]
    assert "[REDACTED]" in record["message"]
    assert record["timestamp"].endswith("+00:00")


def test_configure_logging_uses_rotating_file_and_env_console_level(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIDGE_LOG_LEVEL", "ERROR")
    assert resolve_log_level() == logging.ERROR

    configure_logging(log_dir=tmp_path, console_level=None)
    handlers = logging.getLogger("agent_bridge").handlers
    file_handlers = [h for h in handlers if isinstance(h, logging.handlers.RotatingFileHandler)]
    stream_handlers = [h for h in handlers if type(h) is logging.StreamHandler]
    assert len(file_handlers) == 1
    assert file_handlers[0].maxBytes == LOG_FILE_MAX_BYTES
    assert file_handlers[0].backupCount == LOG_FILE_BACKUP_COUNT
    assert file_handlers[0].level == logging.INFO
    assert len(stream_handlers) == 1
    assert stream_handlers[0].level == logging.ERROR


def test_json_formatter_writes_exception_and_context():
    formatter = JsonFormatter()
    try:
        raise RuntimeError("boom Bearer abc.def-123")
    except RuntimeError:
        import sys

        record = logging.LogRecord(
            "agent_bridge.x",
            logging.ERROR,
            __file__,
            1,
            "failed with ghp_Abcdef1234567890abcdef",
            (),
            sys.exc_info(),
        )
    record.context = {"round": 2, "token": "xai-Abcdef1234567890"}
    payload = json.loads(formatter.format(record))
    raw = json.dumps(payload)
    assert payload["context"]["round"] == 2
    assert "xai-Abcdef1234567890" not in raw
    assert "ghp_Abcdef1234567890abcdef" not in raw
    assert "abc.def-123" not in raw
    assert "Traceback" in payload["exception"]


def test_prune_old_logs_removes_only_expired_log_files(tmp_path):
    now = 2_000_000_000.0
    day = 24 * 60 * 60
    old = now - 10 * day
    fresh = now - 2 * day

    old_jsonl = tmp_path / "old.jsonl"
    old_log = tmp_path / "old.log"
    keep_jsonl = tmp_path / "new.jsonl"
    old_txt = tmp_path / "keep.txt"
    for path, mtime in (
        (old_jsonl, old),
        (old_log, old),
        (keep_jsonl, fresh),
        (old_txt, old),
    ):
        path.write_text("x\n", encoding="utf-8")
        os.utime(path, (mtime, mtime))

    removed = prune_old_logs(tmp_path, retention_days=7, now=now)

    assert sorted(p.name for p in removed) == ["old.jsonl", "old.log"]
    assert not old_jsonl.exists()
    assert not old_log.exists()
    assert keep_jsonl.exists()
    assert old_txt.exists()


def test_log_throttle_limits_emissions_per_key():
    clock = {"now": 10.0}
    throttle = LogThrottle(interval_seconds=5.0, clock=lambda: clock["now"])

    assert throttle.should_emit("heartbeat") is True
    assert throttle.should_emit("heartbeat") is False
    assert throttle.should_emit("other") is True

    clock["now"] = 14.9
    assert throttle.should_emit("heartbeat") is False

    clock["now"] = 15.0
    assert throttle.should_emit("heartbeat") is True


def test_resolve_content_policy_values_and_fallback(monkeypatch):
    monkeypatch.setenv("BRIDGE_LOG_PROMPT_CONTENT", "off")
    assert resolve_content_policy() == "off"
    monkeypatch.setenv("BRIDGE_LOG_PROMPT_CONTENT", "FULL")
    assert resolve_content_policy() == "full"
    monkeypatch.setenv("BRIDGE_LOG_PROMPT_CONTENT", "bogus")
    assert resolve_content_policy() == "redacted"
    monkeypatch.delenv("BRIDGE_LOG_PROMPT_CONTENT", raising=False)
    assert resolve_content_policy() == "redacted"
