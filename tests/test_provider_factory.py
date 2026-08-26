"""Tests for ProviderFactory with Extended Providers."""

import pytest
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_CLAUDE_MODEL,
    DEFAULT_DEEPSEEK_MODEL,
    DEFAULT_GEMINI_MODEL,
    DEFAULT_GROK_MODEL,
    DEFAULT_MISTRAL_MODEL,
    DEFAULT_MOCK_MODEL,
    DEFAULT_OLLAMA_MODEL,
    DEFAULT_OPENAI_MODEL,
    DEFAULT_OPENROUTER_MODEL,
    DEFAULT_PERPLEXITY_MODEL,
    PROVIDER_CLAUDE,
    PROVIDER_DEEPSEEK,
    PROVIDER_GEMINI,
    PROVIDER_GROK,
    PROVIDER_MISTRAL,
    PROVIDER_MOCK,
    PROVIDER_OLLAMA,
    PROVIDER_OPENAI,
    PROVIDER_OPENROUTER,
    PROVIDER_PERPLEXITY,
)
from agent_bridge.exceptions import ConfigError
from agent_bridge.providers.factory import ProviderFactory


def test_factory_creates_mock_adapter():
    config = BridgeConfig(provider=PROVIDER_MOCK)
    adapter = ProviderFactory.create(config)
    res = adapter.send("Hello")
    assert "MockAI" in res


def test_factory_creates_gemini_adapter_with_keys(monkeypatch):
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    config = BridgeConfig(
        provider=PROVIDER_GEMINI,
        gemini_api_keys=["key-1", "key-2"],
    )
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_GEMINI_MODEL


def test_factory_creates_grok_adapter(monkeypatch):
    monkeypatch.delenv("GROK_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_GROK, grok_api_key="xai-123")
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_GROK_MODEL


def test_factory_creates_deepseek_adapter(monkeypatch):
    monkeypatch.delenv("DEEPSEEK_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_DEEPSEEK, deepseek_api_key="ds-123")
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_DEEPSEEK_MODEL


def test_factory_creates_openrouter_adapter(monkeypatch):
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_OPENROUTER, openrouter_api_key="sk-or-123")
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_OPENROUTER_MODEL


def test_factory_creates_mistral_adapter(monkeypatch):
    monkeypatch.delenv("MISTRAL_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_MISTRAL, mistral_api_key="mis-123")
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_MISTRAL_MODEL


def test_factory_creates_ollama_adapter(monkeypatch):
    monkeypatch.delenv("OLLAMA_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_OLLAMA)
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_OLLAMA_MODEL


def test_factory_creates_perplexity_adapter(monkeypatch):
    monkeypatch.delenv("PERPLEXITY_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_PERPLEXITY, perplexity_api_key="pplx-123")
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_PERPLEXITY_MODEL


def test_factory_creates_claude_adapter(monkeypatch):
    monkeypatch.delenv("CLAUDE_MODEL", raising=False)
    config = BridgeConfig(provider=PROVIDER_CLAUDE, anthropic_api_key="sk-ant-123")
    adapter = ProviderFactory.create(config)
    assert adapter is not None
    assert config.get_effective_model() == DEFAULT_CLAUDE_MODEL


def test_factory_raises_config_error_when_keys_missing():
    config = BridgeConfig(provider=PROVIDER_OPENAI, openai_api_key=None)
    with pytest.raises(ConfigError):
        ProviderFactory.create(config)

    config_grok = BridgeConfig(provider=PROVIDER_GROK, grok_api_key=None)
    with pytest.raises(ConfigError):
        ProviderFactory.create(config_grok)
