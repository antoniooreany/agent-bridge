"""Tests for GrokClient adapter."""

import pytest
from unittest.mock import MagicMock
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.grok_client import GrokClient


def test_grok_send_success():
    mock_transport = MagicMock()
    mock_transport.send_chat.return_value = "Grok analysis complete [[BRIDGE_DONE]]"

    client = GrokClient(api_key="xai-test", model="grok-2-latest", transport=mock_transport)
    result = client.send("Review code")

    assert result == "Grok analysis complete [[BRIDGE_DONE]]"
    mock_transport.send_chat.assert_called_once_with(
        api_key="xai-test",
        model="grok-2-latest",
        message="Review code",
    )


def test_grok_send_auth_failure():
    mock_transport = MagicMock()
    mock_transport.send_chat.side_effect = ProviderError("xAI Grok authentication failed (HTTP 401)")

    client = GrokClient(api_key="xai-bad", transport=mock_transport)
    with pytest.raises(ProviderError) as exc_info:
        client.send("Hello")
    assert "xAI Grok authentication failed" in str(exc_info.value)
