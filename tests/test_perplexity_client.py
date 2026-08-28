"""Tests for PerplexityClient (TASK-3 & TASK-4)."""

import pytest
import requests
from agent_bridge.exceptions import AdapterError
from agent_bridge.perplexity_client import PerplexityClient


class MockResponse:
    def __init__(self, status_code: int, json_data=None, text: str = ""):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON")
        return self._json_data


def test_send_returns_text_on_successful_response(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(
            status_code=200,
            json_data={"choices": [{"message": {"content": "Perplexity analysis result"}}]},
        )

    monkeypatch.setattr(requests, "post", mock_post)
    client = PerplexityClient()
    result = client.send("Analyze this code", api_key="valid-key")
    assert result == "Perplexity analysis result"


def test_send_raises_adapter_error_on_401_unauthorized(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(status_code=401, text="Unauthorized: Invalid API key")

    monkeypatch.setattr(requests, "post", mock_post)
    client = PerplexityClient()
    with pytest.raises(AdapterError) as exc_info:
        client.send("Hello", api_key="invalid-key")
    assert "Authentication failed" in str(exc_info.value)


def test_send_raises_adapter_error_on_malformed_json_structure(monkeypatch):
    def mock_post(*args, **kwargs):
        return MockResponse(status_code=200, json_data={"unexpected_payload": []})

    monkeypatch.setattr(requests, "post", mock_post)
    client = PerplexityClient()
    with pytest.raises(AdapterError) as exc_info:
        client.send("Hello", api_key="valid-key")
    assert "missing required fields" in str(exc_info.value)


def test_send_raises_adapter_error_on_network_timeout(monkeypatch):
    def mock_post(*args, **kwargs):
        raise requests.Timeout("Connection timed out after 120s")

    monkeypatch.setattr(requests, "post", mock_post)
    client = PerplexityClient()
    with pytest.raises(AdapterError) as exc_info:
        client.send("Hello", api_key="valid-key")
    assert "timed out" in str(exc_info.value)


@pytest.mark.integration
def test_perplexity_client_integration():
    """Live API integration test for Perplexity client (TASK-4).
    
    Verified on 2026-08-26:
    Ensures that real Perplexity API returns a valid response
    when configured with a valid PERPLEXITY_API_KEY.
    """
    import os
    api_key = os.environ.get("PERPLEXITY_API_KEY")
    if not api_key or api_key == "PERPLEXITY_API_KEY":
        pytest.skip("PERPLEXITY_API_KEY not set or is dummy in environment.")

    client = PerplexityClient()
    result = client.send("Say exactly: Hello test", api_key=api_key)
    assert isinstance(result, str)
    assert len(result) > 0
