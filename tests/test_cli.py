"""Tests for CLI entrypoint (TASK-4)."""

import pytest
from agent_bridge.cli import main
from agent_bridge.constants import DEFAULT_STOP_WORD


def test_cli_prints_error_when_api_key_missing_for_provider(monkeypatch, capsys):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    exit_code = main(["--prompt", "Hello world", "--provider", "openai"])
    assert exit_code != 0
    captured = capsys.readouterr()
    assert "OPENAI_API_KEY is required" in captured.err or "Error:" in captured.err


def test_cli_prints_progress_and_final_result_on_stop_word(monkeypatch, capsys):
    from agent_bridge.antigravity_adapter import AntigravityAdapter
    monkeypatch.setattr(
        AntigravityAdapter,
        "send",
        lambda self, msg: f"Task completed:\n{DEFAULT_STOP_WORD}",
    )

    exit_code = main(["--prompt", "Start my task", "--provider", "mock", "--first-turn", "antigravity"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "Round 1" in captured.out
    assert DEFAULT_STOP_WORD in captured.out
    assert "STOP WORD DETECTED" in captured.out or "FINAL RESULT" in captured.out
