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
