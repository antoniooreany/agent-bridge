"""Tests for configuration loading (TASK-5 & TASK-17)."""

import pytest
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_MAX_ROUNDS,
    DEFAULT_PERPLEXITY_MODEL,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
    PROVIDER_MOCK,
    PROVIDER_PERPLEXITY,
)
from agent_bridge.exceptions import ConfigError


def test_missing_api_key_raises_config_error_when_provider_requires_key(monkeypatch):
    monkeypatch.setenv("BRIDGE_PROVIDER", "perplexity")
    monkeypatch.delenv("PERPLEXITY_API_KEY", raising=False)
    with pytest.raises(ConfigError) as exc_info:
        BridgeConfig.load_from_env()
    assert "PERPLEXITY_API_KEY is required" in str(exc_info.value)


def test_defaults_applied_when_optional_vars_absent(monkeypatch):
    monkeypatch.setenv("PERPLEXITY_API_KEY", "test-key-123")
    monkeypatch.delenv("BRIDGE_STOP_WORD", raising=False)
    monkeypatch.delenv("BRIDGE_MAX_ROUNDS", raising=False)
    monkeypatch.delenv("BRIDGE_MODEL", raising=False)

    config = BridgeConfig.load_from_env()
    assert config.api_key == "test-key-123"
    assert config.stop_word == DEFAULT_STOP_WORD
    assert config.max_rounds == DEFAULT_MAX_ROUNDS
    assert config.model == DEFAULT_PERPLEXITY_MODEL
    assert config.round_delay_seconds == DEFAULT_ROUND_DELAY_SECONDS


def test_explicit_env_values_override_defaults(monkeypatch):
    monkeypatch.setenv("PERPLEXITY_API_KEY", "custom-key")
    monkeypatch.setenv("BRIDGE_STOP_WORD", "DONE_SIGNAL")
    monkeypatch.setenv("BRIDGE_MAX_ROUNDS", "15")
    monkeypatch.setenv("BRIDGE_MODEL", "sonar-reasoning")
    monkeypatch.setenv("BRIDGE_ROUND_DELAY_SECONDS", "2.5")

    config = BridgeConfig.load_from_env()
    assert config.api_key == "custom-key"
    assert config.stop_word == "DONE_SIGNAL"
    assert config.max_rounds == 15
    assert config.model == "sonar-reasoning"
    assert config.round_delay_seconds == 2.5
