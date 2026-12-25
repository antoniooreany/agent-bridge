"""TDD tests for detailed per-round JSONL ping-pong logging."""

import json
from pathlib import Path
from agent_bridge.jsonl_logger import PingPongJsonlLogger


def test_jsonl_logger_records_round_stderr_exit_code_and_redacts_secrets(tmp_path: Path):
    log_file = tmp_path / "sessions" / "pingpong.jsonl"
    logger = PingPongJsonlLogger(log_file, session_id="sess-001")

    logger.log_round(
        round_num=1,
        sender="opencode",
        receiver="gemini",
        prompt="Use token sk-secret-1234567890abcdef to inspect repo",
        received="[[BRIDGE_DONE]]",
        duration_seconds=1.42,
        exit_code=2,
        stderr="WARN: rate limit hit\n",
        command=["opencode", "run", "prompt"],
    )

    assert log_file.exists()
    lines = log_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1

    rec = json.loads(lines[0])
    assert rec["session_id"] == "sess-001"
    assert rec["round"] == 1
    assert rec["sender"] == "opencode"
    assert rec["receiver"] == "gemini"
    assert rec["exit_code"] == 2
    assert "rate limit hit" in rec["stderr"]
    assert rec["char_count"] == len("[[BRIDGE_DONE]]")
    assert "sk-secret-1234567890abcdef" not in lines[0]
    assert "timestamp" in rec

def test_jsonl_logger_redacts_github_tokens_in_command(tmp_path):
    from agent_bridge.jsonl_logger import PingPongJsonlLogger
    import json

    log_path = tmp_path / "github_tokens.jsonl"
    logger = PingPongJsonlLogger(log_path, "gh-redact-test")
    ghp = "ghp_FakeGitHubToken9876543210"
    pat = "github_pat_FakePatToken1234567890"
    logger.log_round(
        round_num=1,
        sender="ai",
        receiver="antigravity",
        prompt="check",
        received="ok",
        duration_seconds=0.1,
        exit_code=0,
        stderr="",
        command=["opencode", "run", f"--token={ghp}", "--api-key", pat],
    )
    raw = log_path.read_text(encoding="utf-8")
    assert ghp not in raw
    assert pat not in raw
    record = json.loads(raw.strip())
    assert record["command"]
