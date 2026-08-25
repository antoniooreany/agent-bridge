"""Tests for ClaudeClient (TASK-14)."""

import pytest
import requests
from agent_bridge.exceptions import AdapterError
from agent_bridge.providers.claude_client import ClaudeClient


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_claude_send_success(monkeypatch):
    def mock_post(*args, **kwargs):
        headers = kwargs.get("headers", {})
        assert headers.get("x-api-key") == "sk-ant-test"
        return MockResponse(
            status_code=200,
            json_data={"content": [{"type": "text", "text": "Claude response"}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = ClaudeClient()
    result = client.send("Hello", api_key="sk-ant-test", model="claude-3-7-sonnet-20250219")
    assert result == "Claude response"


def test_claude_send_auth_failure(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(status_code=401, text="Invalid API key")

    monkeypatch.setattr(requests, "post", mock_post)
    client = ClaudeClient()
    with pytest.raises(AdapterError) as exc_info:
        client.send("Hello", api_key="bad-key")
    assert "Authentication failed" in str(exc_info.value)
