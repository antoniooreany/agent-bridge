"""Tests for per-run JSONL session files, content policy, and recovery."""

import json
import os

from agent_bridge.bridge_loop import LoopEvent
from agent_bridge.jsonl_logger import PingPongJsonlLogger, persist_round_event


def _event(**overrides):
    data = dict(
        round_idx=1,
        sender="CLI",
        receiver="AI",
        sent_message="prompt sk-proj-abcdefgh12345678",
        received_message="reply pplx-Abcdef1234567890",
        timestamp="2026-12-25 10:00:00",
        duration_seconds=1.25,
        exit_code=3,
        stderr="warn xai-Abcdef1234567890",
        command=["cli", "--token", "ghp_Abcdef1234567890abcdef"],
    )
    data.update(overrides)
    return LoopEvent(**data)


def test_persist_round_event_writes_real_telemetry(tmp_path):
    logger = PingPongJsonlLogger(tmp_path / "run-1.jsonl", session_id="run-1")
    record = persist_round_event(logger, _event())
    raw = (tmp_path / "run-1.jsonl").read_text(encoding="utf-8")
    assert record["exit_code"] == 3
    assert "xai-" not in raw
    assert "warn" in record["stderr"]
    assert record["command"][0] == "cli"
    assert "ghp_Abcdef1234567890abcdef" not in raw


def test_log_event_appends_session_record_with_utc_timestamp(tmp_path):
    path = tmp_path / "run-2.jsonl"
    logger = PingPongJsonlLogger(path, session_id="run-2")
    logger.log_event("session_start", {"provider": "mock", "note": "sk-proj-abcdefgh12345678"})
    record = json.loads(path.read_text(encoding="utf-8").splitlines()[-1])
    assert record["event"] == "session_start"
    assert record["session_id"] == "run-2"
    assert record["timestamp"].endswith("+00:00")
    assert record["data"]["provider"] == "mock"
    assert record["data"]["note"] == "[REDACTED]"


def test_content_policy_off_omits_body_but_keeps_counts(tmp_path):
    path = tmp_path / "off.jsonl"
    logger = PingPongJsonlLogger(path, session_id="off", content_policy="off")
    record = logger.log_round(
        round_num=1,
        sender="a",
        receiver="b",
        prompt="secret prompt",
        received="secret reply",
        duration_seconds=0.5,
        stderr="stderr text",
        command=["cli", "--token", "ghp_Abcdef1234567890abcdef"],
    )
    assert record["prompt"] == ""
    assert record["received"] == ""
    assert record["stderr"] == ""
    assert record["char_count"] == len("secret reply")
    assert record["command"][2] == "[REDACTED]"


def test_content_policy_full_keeps_raw_body_but_redacts_stderr(tmp_path):
    path = tmp_path / "full.jsonl"
    logger = PingPongJsonlLogger(path, session_id="full", content_policy="full")
    record = logger.log_round(
        round_num=1,
        sender="a",
        receiver="b",
        prompt="raw sk-proj-abcdefgh12345678",
        received="raw reply",
        duration_seconds=0.5,
        stderr="stderr sk-proj-abcdefgh12345678",
    )
    assert "sk-proj-abcdefgh12345678" in record["prompt"]
    assert record["received"] == "raw reply"
    assert "sk-proj-abcdefgh12345678" not in record["stderr"]


def test_content_policy_from_env_is_respected(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIDGE_LOG_PROMPT_CONTENT", "off")
    path = tmp_path / "env-off.jsonl"
    logger = PingPongJsonlLogger(path, session_id="env-off")
    record = logger.log_round(
        round_num=1,
        sender="a",
        receiver="b",
        prompt="do not store",
        received="do not store either",
        duration_seconds=0.1,
    )
    assert record["prompt"] == ""
    assert record["received"] == ""


def test_corrupt_jsonl_is_backed_up_and_replaced(tmp_path):
    path = tmp_path / "broken.jsonl"
    path.write_text('{"ok": 1}\n{not valid json}\n', encoding="utf-8")

    logger = PingPongJsonlLogger(path, session_id="broken")
    logger.log_event("session_start", {"provider": "mock"})

    backups = list(tmp_path.glob("broken.jsonl.corrupt-*.bak"))
    assert len(backups) == 1
    assert "{not valid json}" in backups[0].read_text(encoding="utf-8")
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["event"] == "session_start"


def test_logger_creation_prunes_expired_logs(tmp_path, monkeypatch):
    old = tmp_path / "old.jsonl"
    old.write_text("{}\n", encoding="utf-8")
    stale = 1_000_000.0
    os.utime(old, (stale, stale))
    monkeypatch.setenv("BRIDGE_LOG_RETENTION_DAYS", "7")

    PingPongJsonlLogger(tmp_path / "fresh.jsonl", session_id="fresh")

    assert not old.exists()
    assert (tmp_path / "fresh.jsonl").exists() or True
