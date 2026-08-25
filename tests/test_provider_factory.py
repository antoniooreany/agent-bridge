"""Tests for ProviderFactory (TASK-17)."""

import pytest
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_GEMINI_MODEL,
    DEFAULT_MOCK_MODEL,
    DEFAULT_OPENAI_MODEL,
    PROVIDER_GEMINI,
    PROVIDER_MOCK,
    PROVIDER_OPENAI,
)
from agent_bridge.exceptions import ConfigError
from agent_bridge.providers.factory import ProviderFactory


def test_factory_creates_mock_adapter():
    config = BridgeConfig(provider=PROVIDER_MOCK)
    adapter = ProviderFactory.create(config)
    res = adapter.send("Hello")
    assert "MockAI" in res


def test_factory_creates_gemini_adapter_with_keys():
    config = BridgeConfig(
        provider=PROVIDER_GEMINI,
        gemini_api_keys=["key-1", "key-2"],
    )
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_GEMINI_MODEL


def test_factory_raises_config_error_when_keys_missing():
    config = BridgeConfig(provider=PROVIDER_OPENAI, openai_api_key=None)
    with pytest.raises(ConfigError):
        ProviderFactory.create(config)
