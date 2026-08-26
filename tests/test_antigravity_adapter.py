"""Tests for AntigravityAdapter with project context support."""

import pytest
from agent_bridge.antigravity_adapter import AntigravityAdapter
from agent_bridge.exceptions import AdapterError


class MockResponseWithText:
    def __init__(self, text: str):
        self.text = text


def test_send_passes_project_dir_to_runner():
    received_ctx = {}

    def custom_runner(msg, project_dir=None):
        received_ctx["dir"] = project_dir
        return "Response from context"

    adapter = AntigravityAdapter(runner=custom_runner, project_dir="/custom/project/dir")
    result = adapter.send("Hello")
    assert result == "Response from context"
    assert received_ctx["dir"] == "/custom/project/dir"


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
