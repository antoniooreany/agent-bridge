"""Tests for CLI entrypoint (TASK-11)."""

import pytest
from origin_bridge.cli import main


def test_cli_prints_error_when_api_key_missing(monkeypatch, capsys):
    monkeypatch.delenv("PERPLEXITY_API_KEY", raising=False)
    exit_code = main(["--prompt", "Hello world"])
    assert exit_code != 0
    captured = capsys.readouterr()
    assert "PERPLEXITY_API_KEY" in captured.err or "PERPLEXITY_API_KEY" in captured.out


def test_cli_prints_progress_and_final_result_on_stop_word(monkeypatch, capsys):
    monkeypatch.setenv("PERPLEXITY_API_KEY", "mock-key")

    from origin_bridge.antigravity_adapter import AntigravityAdapter
    from origin_bridge.perplexity_client import PerplexityClient

    monkeypatch.setattr(
        AntigravityAdapter,
        "send",
        lambda self, msg: "Task completed: ЗАВершено",
    )

    exit_code = main(["--prompt", "Start my task", "--first-turn", "antigravity"])
    assert exit_code == 0
    captured = capsys.readouterr()
    assert "Round 1" in captured.out
    assert "Task completed: ЗАВершено" in captured.out
    assert "STOP WORD DETECTED" in captured.out or "FINAL RESULT" in captured.out


def test_cli_handles_adapter_error_gracefully(monkeypatch, capsys):
    monkeypatch.setenv("PERPLEXITY_API_KEY", "mock-key")

    from origin_bridge.antigravity_adapter import AntigravityAdapter

    def mock_fail(self, msg):
        raise RuntimeError("Crash in subprocess")

    monkeypatch.setattr(AntigravityAdapter, "send", mock_fail)

    exit_code = main(["--prompt", "Start", "--first-turn", "antigravity"])
    assert exit_code != 0
    captured = capsys.readouterr()
    assert "Error:" in captured.err or "Error:" in captured.out
