"""Tests for OpenAIClient (TASK-6)."""

import pytest
import requests
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_client import OpenAIClient


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_openai_send_success(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "ChatGPT answer"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = OpenAIClient()
    result = client.send("Hello", api_key="sk-test", model="gpt-4o")
    assert result == "ChatGPT answer"


def test_openai_send_auth_failure(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(status_code=401, text="Incorrect API key")

    monkeypatch.setattr(requests, "post", mock_post)
    client = OpenAIClient()
    with pytest.raises(ProviderError) as exc_info:
        client.send("Hello", api_key="bad-key")
    assert "Authentication failed" in str(exc_info.value)
