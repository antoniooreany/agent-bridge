"""Tests for MistralClient adapter."""

import pytest
from unittest.mock import MagicMock
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.mistral_client import MistralClient


def test_mistral_send_success():
    mock_transport = MagicMock()
    mock_transport.send_chat.return_value = "Mistral Codestral response [[BRIDGE_DONE]]"

    client = MistralClient(api_key="mis-test", model="codestral-latest", transport=mock_transport)
    result = client.send("Generate function")

    assert result == "Mistral Codestral response [[BRIDGE_DONE]]"
    mock_transport.send_chat.assert_called_once_with(
        api_key="mis-test",
        model="codestral-latest",
        message="Generate function",
    )


def test_mistral_send_auth_failure():
    mock_transport = MagicMock()
    mock_transport.send_chat.side_effect = ProviderError("Mistral AI authentication failed (HTTP 401)")

    client = MistralClient(api_key="mis-bad", transport=mock_transport)
    with pytest.raises(ProviderError) as exc_info:
        client.send("Hello")
    assert "Mistral AI authentication failed" in str(exc_info.value)
