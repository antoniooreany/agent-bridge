"""Tests for DeepSeekClient adapter."""

import pytest
from unittest.mock import MagicMock
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.deepseek_client import DeepSeekClient


def test_deepseek_send_success():
    mock_transport = MagicMock()
    mock_transport.send_chat.return_value = "DeepSeek reasoning complete [[BRIDGE_DONE]]"

    client = DeepSeekClient(api_key="ds-test", model="deepseek-chat", transport=mock_transport)
    result = client.send("Analyze code")

    assert result == "DeepSeek reasoning complete [[BRIDGE_DONE]]"
    mock_transport.send_chat.assert_called_once_with(
        api_key="ds-test",
        model="deepseek-chat",
        message="Analyze code",
    )


def test_deepseek_send_auth_failure():
    mock_transport = MagicMock()
    mock_transport.send_chat.side_effect = ProviderError("DeepSeek authentication failed (HTTP 401)")

    client = DeepSeekClient(api_key="ds-bad", transport=mock_transport)
    with pytest.raises(ProviderError) as exc_info:
        client.send("Hello")
    assert "DeepSeek authentication failed" in str(exc_info.value)
