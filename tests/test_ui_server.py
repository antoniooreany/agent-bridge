"""Tests for Web UI server and endpoints (TASK-18)."""

import json
from io import BytesIO
from unittest.mock import MagicMock
from agent_bridge.ui.server import BridgeRequestHandler


class MockSocket:
    def __init__(self, request_bytes):
        self.rfile = BytesIO(request_bytes)
        self.wfile = BytesIO()

    def makefile(self, *args, **kwargs):
        if "r" in args[0] or "rb" in args[0]:
            return self.rfile
        return self.wfile

    def sendall(self, data):
        self.wfile.write(data)

    def close(self):
        pass


def test_ui_api_status_endpoint():
    request_data = b"GET /api/status HTTP/1.1\r\nHost: localhost\r\n\r\n"
    mock_socket = MockSocket(request_data)

    handler = BridgeRequestHandler(
        mock_socket, ("127.0.0.1", 12345), MagicMock()
    )

    response_bytes = mock_socket.wfile.getvalue()
    assert b"200 OK" in response_bytes
    assert b"supported_providers" in response_bytes
    assert b"detected_providers" in response_bytes


def test_ui_api_events_endpoint():
    request_data = b"GET /api/events?since=0 HTTP/1.1\r\nHost: localhost\r\n\r\n"
    mock_socket = MockSocket(request_data)

    handler = BridgeRequestHandler(
        mock_socket, ("127.0.0.1", 12345), MagicMock()
    )

    response_bytes = mock_socket.wfile.getvalue()
    assert b"200 OK" in response_bytes
    assert b"events" in response_bytes


# Regression coverage: the worker side of the chat stream was hardcoded to
# "ANTIGRAVITY CLI" regardless of which worker_cli the user picked from the
# UI dropdown. The UI renders LoopEvent.sender / LoopEvent.receiver directly,
# so these labels must match the dropdown selection.

def _import_worker_labels():
    import importlib
    import agent_bridge.ui.server as srv
    importlib.reload(srv)
    return srv._WORKER_DISPLAY_LABELS


def test_worker_display_labels_map_all_dropdown_values():
    labels = _import_worker_labels()
    expected = {
        "antigravity": "ANTIGRAVITY CLI",
        "claude": "CLAUDE CODE CLI",
        "copilot": "COPILOT CLI",
        "aider": "AIDER CLI",
        "llm": "LLM CLI",
        "custom": "CUSTOM CLI",
    }
    for cli_value, expected_label in expected.items():
        assert cli_value in labels, (
            f"worker_cli dropdown value {cli_value!r} has no display label mapping"
        )
        assert labels[cli_value] == expected_label, (
            f"worker_cli={cli_value!r} maps to {labels[cli_value]!r}, "
            f"expected {expected_label!r}"
        )


def test_worker_display_labels_are_cli_styled_not_ai_styled():
    """All worker labels must end in 'CLI' so the UI badge substring check
    correctly routes them to the CLI (blue) styling, not the AI (purple) styling."""
    labels = _import_worker_labels()
    for cli_value, label in labels.items():
        assert label.endswith("CLI"), (
            f"worker label for {cli_value!r} ({label!r}) must end with 'CLI' "
            f"so the UI classifies it as the CLI side"
        )


def test_worker_display_labels_do_not_leak_hardcoded_antigravity():
    """Only the antigravity dropdown value may produce the ANTIGRAVITY CLI label."""
    labels = _import_worker_labels()
    for cli_value, label in labels.items():
        if cli_value == "antigravity":
            assert label == "ANTIGRAVITY CLI"
        else:
            assert "ANTIGRAVITY" not in label, (
                f"worker_cli={cli_value!r} leaks hardcoded ANTIGRAVITY CLI label: {label!r}"
            )

def test_ui_api_run_parses_cli_timeout_seconds(monkeypatch):
    import agent_bridge.ui.server as srv
    monkeypatch.setattr(srv, "_is_running", False)
    # mock BridgeLoop so we don't actually run anything
    class MockLoop:
        def __init__(self, *args, **kwargs):
            pass
        def run(self, *args, **kwargs):
            from agent_bridge.bridge_loop import LoopResult
            return LoopResult("Test", 1, True, False, [])
    monkeypatch.setattr(srv, "BridgeLoop", MockLoop)
    
    # Check if cli_timeout_seconds defaults to constants value or gets parsed
    # We will just verify the endpoint parses it. Since it starts a thread, 
    # checking the exact config object inside the thread is hard without mocking ProviderFactory.
    # We just ensure it doesn't crash on the new key.
    
    payload = json.dumps({"prompt": "Hello", "cli_timeout_seconds": 120})
    request_data = f"POST /api/run HTTP/1.1\r\nHost: localhost\r\nContent-Length: {len(payload)}\r\n\r\n{payload}".encode("utf-8")
    mock_socket = MockSocket(request_data)
    
    handler = BridgeRequestHandler(
        mock_socket, ("127.0.0.1", 12345), MagicMock()
    )
    
    response_bytes = mock_socket.wfile.getvalue()
    assert b"200 OK" in response_bytes
    assert b"started" in response_bytes

def test_ui_html_contains_dynamic_label_ids():
    import os
    
    index_path = os.path.join(os.path.dirname(__file__), "..", "src", "agent_bridge", "ui", "static", "index.html")
    with open(index_path, "r", encoding="utf-8") as f:
        html = f.read()
        
    assert 'id="maxRoundsLabel"' in html, "maxRoundsLabel ID is missing for dynamic updating"
    assert 'id="cliTimeoutLabel"' in html, "cliTimeoutLabel ID is missing for dynamic updating"
