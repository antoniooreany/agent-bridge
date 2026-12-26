"""Tests for CLI JSONL persistence and provider log callback wiring."""

import json

from agent_bridge.antigravity_adapter import AntigravityAdapter
from agent_bridge.cli import main
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import DEFAULT_STOP_WORD, PROVIDER_GEMINI
from agent_bridge.providers.factory import ProviderFactory


def test_cli_run_persists_jsonl_session_with_round_and_end(tmp_path, monkeypatch):
    monkeypatch.setenv("BRIDGE_LOG_DIR", str(tmp_path))
    monkeypatch.setattr(
        AntigravityAdapter,
        "send",
        lambda self, msg: f"Task completed:\n{DEFAULT_STOP_WORD}",
    )

    exit_code = main(["--prompt", "Start", "--provider", "mock", "--first-turn", "antigravity"])
    assert exit_code == 0

    session_files = list(tmp_path.glob("*.jsonl"))
    assert len(session_files) == 1
    session_file = session_files[0]
    records = [json.loads(line) for line in session_file.read_text(encoding="utf-8").splitlines()]
    events = [r.get("event") for r in records if "event" in r]
    rounds = [r for r in records if "round" in r]
    assert events[0] == "session_start"
    assert events[-1] == "session_end"
    assert len(rounds) == 1
    assert rounds[0]["exit_code"] is None
    assert rounds[0]["stderr"] == ""
    assert rounds[0]["command"] == []
    assert rounds[0]["session_id"] == session_file.stem
    assert all(r["session_id"] == session_file.stem for r in records)
    end = [r for r in records if r.get("event") == "session_end"][-1]
    assert end["data"]["stopped_by_stop_word"] is True
    assert end["data"]["total_rounds"] == 1
    assert (tmp_path / "agent_bridge.log").exists()


def test_provider_factory_passes_log_callback_to_gemini():
    seen = []
    config = BridgeConfig(provider=PROVIDER_GEMINI, gemini_api_keys=["k1"], model="gemini-3-flash-preview")
    client = ProviderFactory.create(config, log_cb=seen.append)
    assert client._stream_cb is seen.append
