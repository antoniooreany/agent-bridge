"""Tests for OpenRouterClient adapter."""

import pytest
from unittest.mock import MagicMock
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openrouter_client import OpenRouterClient


def test_openrouter_send_success():
    mock_transport = MagicMock()
    mock_transport.send_chat.return_value = "OpenRouter response [[BRIDGE_DONE]]"

    client = OpenRouterClient(api_key="sk-or-test", model="anthropic/claude-3.7-sonnet", transport=mock_transport)
    result = client.send("Hello OpenRouter")

    assert result == "OpenRouter response [[BRIDGE_DONE]]"
    mock_transport.send_chat.assert_called_once_with(
        api_key="sk-or-test",
        model="anthropic/claude-3.7-sonnet",
        message="Hello OpenRouter",
    )


def test_openrouter_send_auth_failure():
    mock_transport = MagicMock()
    mock_transport.send_chat.side_effect = ProviderError("OpenRouter authentication failed (HTTP 401)")

    client = OpenRouterClient(api_key="sk-or-bad", transport=mock_transport)
    with pytest.raises(ProviderError) as exc_info:
        client.send("Hello")
    assert "OpenRouter authentication failed" in str(exc_info.value)
