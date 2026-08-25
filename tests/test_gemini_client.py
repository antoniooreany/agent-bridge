"""Tests for GeminiClient with multi-key rotation (TASK-7)."""

import pytest
import requests
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.gemini_client import GeminiClient


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_gemini_send_success(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Gemini 2.5 Pro response"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = GeminiClient(api_keys=["gemini-key-1"])
    result = client.send("Hello", model="gemini-2.5-pro")
    assert result == "Gemini 2.5 Pro response"


def test_gemini_multi_key_rotation_on_429(monkeypatch):
    calls = []

    def mock_post(url, headers, *args, **kwargs):
        auth = headers.get("Authorization", "")
        calls.append(auth)
        if "gemini-key-1" in auth:
            return MockResponse(status_code=429, text="Resource Exhausted / Rate Limit")
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Recovered using Key 2"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = GeminiClient(api_keys=["gemini-key-1", "gemini-key-2", "gemini-key-3", "gemini-key-4"])
    result = client.send("Hello")

    assert result == "Recovered using Key 2"
    assert len(calls) == 2
    assert "gemini-key-1" in calls[0]
    assert "gemini-key-2" in calls[1]
