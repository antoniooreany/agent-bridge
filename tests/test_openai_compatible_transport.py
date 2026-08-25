"""Tests for OpenAI-Compatible Transport (TASK-5)."""

import pytest
import requests
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_transport_sends_and_extracts_content(monkeypatch):
    def mock_post(url, headers, json, timeout):
        assert headers["Authorization"] == "Bearer test-key"
        assert json["model"] == "test-model"
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Transport response"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    transport = OpenAICompatibleTransport(base_url="https://api.example.com/v1/chat/completions")
    result = transport.send(message="Hi", model="test-model", api_key="test-key")
    assert result == "Transport response"


def test_transport_raises_on_auth_error(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(status_code=401, text="Unauthorized")

    monkeypatch.setattr(requests, "post", mock_post)
    transport = OpenAICompatibleTransport(base_url="https://api.example.com/v1/chat/completions")
    with pytest.raises(ProviderError) as exc_info:
        transport.send(message="Hi", model="test-model")
    assert "Authentication failed" in str(exc_info.value)
