"""Tests for GeminiClient with multi-key rotation and auto-retry on 429."""

import pytest
import requests
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.gemini_client import GeminiClient, extract_retry_delay_seconds


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_extract_retry_delay_seconds():
    msg = "Quota exceeded... Please retry in 21.597s."
    delay = extract_retry_delay_seconds(msg)
    assert delay == pytest.approx(21.597, 0.01)

    msg_json = '{"retryDelay": "15s"}'
    delay_json = extract_retry_delay_seconds(msg_json)
    assert delay_json == 15.0


def test_gemini_send_success(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Gemini 3.1 Pro response"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = GeminiClient(api_keys=["gemini-key-1"])
    result = client.send("Hello", model="gemini-3.1-pro-preview")
    assert result == "Gemini 3.1 Pro response"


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


def test_gemini_single_key_auto_retry_recovers(monkeypatch):
    attempts = [0]

    def mock_post(*args, **kwargs):
        attempts[0] += 1
        if attempts[0] == 1:
            return MockResponse(status_code=429, text="Please retry in 0.1s.")
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Success on retry"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = GeminiClient(api_keys=["gemini-key-1"], max_retries=2)
    result = client.send("Hello")
    assert result == "Success on retry"
    assert attempts[0] == 2

def test_gemini_503_retry_recovers(monkeypatch):
    attempts = [0]

    def mock_post(*args, **kwargs):
        attempts[0] += 1
        if attempts[0] == 1:
            return MockResponse(status_code=503, text="This model is currently experiencing high demand. Spikes in demand are usually temporary. Please try again later.")
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Success on 503 retry"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = GeminiClient(api_keys=["gemini-key-1"], max_retries=2)
    result = client.send("Hello")
    assert result == "Success on 503 retry"
    assert attempts[0] == 2
