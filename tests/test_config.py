"""Tests for configuration loading (TASK-9)."""

import pytest
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_MAX_ROUNDS,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
    PROVIDER_OPENAI,
)
from agent_bridge.exceptions import ConfigError


def test_missing_api_key_raises_config_error_when_openai_selected(monkeypatch):
    monkeypatch.setenv("BRIDGE_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigError) as exc_info:
        BridgeConfig.load_from_env()
    assert "OPENAI_API_KEY is required" in str(exc_info.value)


def test_defaults_applied_when_optional_vars_absent(monkeypatch):
    monkeypatch.setenv("BRIDGE_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-123")
    monkeypatch.delenv("BRIDGE_STOP_WORD", raising=False)
    monkeypatch.delenv("BRIDGE_MAX_ROUNDS", raising=False)
    monkeypatch.delenv("BRIDGE_MODEL", raising=False)

    config = BridgeConfig.load_from_env()
    assert config.api_key == "test-key-123"
    assert config.stop_word == DEFAULT_STOP_WORD
    assert config.max_rounds == DEFAULT_MAX_ROUNDS
    assert config.model == DEFAULT_OPENAI_MODEL
    assert config.round_delay_seconds == DEFAULT_ROUND_DELAY_SECONDS

def test_default_cli_timeout_is_60s(monkeypatch):
    monkeypatch.setenv("BRIDGE_PROVIDER", "mock")
    monkeypatch.delenv("BRIDGE_CLI_TIMEOUT_SECONDS", raising=False)
    
    config = BridgeConfig.load_from_env()
    assert config.cli_timeout_seconds == 60.0

