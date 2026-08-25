"""Tests for OllamaClient (TASK-8)."""

import pytest
import requests
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.ollama_client import OllamaClient


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_ollama_send_success(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Ollama local Qwen response"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = OllamaClient()
    result = client.send("Hello", model="qwen2.5-coder")
    assert result == "Ollama local Qwen response"


def test_ollama_connection_error_raises_clear_instruction(monkeypatch):
    def mock_post(*args, **kwargs):
        raise requests.RequestException("Connection refused")

    monkeypatch.setattr(requests, "post", mock_post)
    client = OllamaClient()
    with pytest.raises(ProviderError) as exc_info:
        client.send("Hello")
    assert "Could not connect to Ollama daemon" in str(exc_info.value)
