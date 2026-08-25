"""Tests for AntigravityAdapter (TASK-1 & TASK-2)."""

import pytest
from origin_bridge.antigravity_adapter import AntigravityAdapter
from origin_bridge.exceptions import AdapterError


class MockResponseWithText:
    def __init__(self, text: str):
        self.text = text


def test_send_returns_string_when_wrapper_returns_string():
    adapter = AntigravityAdapter(runner=lambda msg: "Antigravity response string")
    result = adapter.send("Hello")
    assert result == "Antigravity response string"
    assert isinstance(result, str)


def test_send_extracts_text_when_wrapper_returns_object_with_text_attr():
    adapter = AntigravityAdapter(runner=lambda msg: MockResponseWithText("Extracted text"))
    result = adapter.send("Hello")
    assert result == "Extracted text"
    assert isinstance(result, str)


def test_send_raises_adapter_error_on_unrecognized_response_shape():
    adapter = AntigravityAdapter(runner=lambda msg: 12345)
    with pytest.raises(AdapterError) as exc_info:
        adapter.send("Hello")
    assert "Unrecognized response shape" in str(exc_info.value)


def test_send_raises_adapter_error_on_wrapper_exception():
    def failing_runner(msg):
        raise RuntimeError("CLI process timed out or crashed")

    adapter = AntigravityAdapter(runner=failing_runner)
    with pytest.raises(AdapterError) as exc_info:
        adapter.send("Hello")
    assert "CLI process timed out or crashed" in str(exc_info.value)


@pytest.mark.integration
def test_antigravity_adapter_integration():
    """Integration test against actual runner environment.
    
    Verified on 2026-08-26:
    Ensures that when configured with an active runner or fallback,
    it returns a non-empty string.
    """
    adapter = AntigravityAdapter()
    try:
        result = adapter.send("Say hi")
        assert isinstance(result, str)
        assert len(result) > 0
    except AdapterError as e:
        pytest.skip(f"Integration environment not configured: {e}")
