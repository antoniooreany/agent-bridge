"""Tests for UI telemetry safety and JSONL failure visibility."""

import json
from io import BytesIO
from unittest.mock import MagicMock

import pytest

import agent_bridge.ui.server as srv
from agent_bridge.bridge_loop import LoopEvent


class _MockSocket:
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


def _request(raw):
    sock = _MockSocket(raw)
    srv.BridgeRequestHandler(sock, ("127.0.0.1", 12345), MagicMock())
    return sock.wfile.getvalue()


def _get_events(since=0):
    raw = (
        f"GET /api/events?since={since} HTTP/1.1\r\nHost: localhost\r\n\r\n"
    ).encode("utf-8")
    body = _request(raw).split(b"\r\n\r\n", 1)[1]
    return json.loads(body)


@pytest.fixture(autouse=True)
def _reset_queue(monkeypatch):
    monkeypatch.setattr(srv, "_events_queue", [])
    monkeypatch.setattr(srv, "_events_dropped", 0, raising=False)
    monkeypatch.setattr(srv, "_is_running", False, raising=False)
    yield


def test_ui_response_has_no_wildcard_cors_header():
    response = _request(b"GET /api/events?since=0 HTTP/1.1\r\nHost: localhost\r\n\r\n")
    assert b"Access-Control-Allow-Origin" not in response


def test_event_queue_is_bounded_and_keeps_index_consistent(monkeypatch):
    monkeypatch.setattr(srv, "MAX_UI_EVENTS", 3)
    for idx in range(5):
        srv._emit_log("INFO", "TEST", f"message {idx}")

    page = _get_events(0)
    assert len(page["events"]) == 3
    assert page["next_idx"] == 5
    assert [e["message"] for e in page["events"]] == ["message 2", "message 3", "message 4"]

    page = _get_events(3)
    assert [e["message"] for e in page["events"]] == ["message 3", "message 4"]


def test_emit_log_redacts_secret_in_queue():
    srv._emit_log("INFO", "TEST", "token sk-proj-abcdefgh12345678 and xai-Abcdef1234567890")
    page = _get_events(0)
    message = page["events"][0]["message"]
    assert "sk-proj-abcdefgh12345678" not in message
    assert "xai-Abcdef1234567890" not in message
    assert "[REDACTED]" in message


def test_persist_round_jsonl_visible_failure_emits_error_log(monkeypatch):
    class _BrokenLogger:
        def log_round(self, **kwargs):
            raise OSError("disk full")

    event = LoopEvent(
        round_idx=1,
        sender="a",
        receiver="b",
        sent_message="p",
        received_message="r",
        timestamp="t",
        duration_seconds=0.1,
    )
    result = srv.persist_round_jsonl(event, logger=_BrokenLogger())
    assert result is None
    assert srv._events_queue
    last = srv._events_queue[-1]
    assert last["level"] == "ERROR"
    assert last["source"] == "JSONL"
    assert "disk full" in last["message"]


def test_ui_run_accepts_non_cli_first_turn(monkeypatch):
    class _StopWorker(RuntimeError):
        pass

    def _raise(*args, **kwargs):
        raise _StopWorker("stop worker for test")

    monkeypatch.setattr(srv.ProviderFactory, "create", staticmethod(_raise))
    payload = json.dumps(
        {"prompt": "Hello", "provider": "mock", "first_turn": "ai", "worker_cli": "mock"}
    )
    raw = (
        "POST /api/run HTTP/1.1\r\nHost: localhost\r\n"
        f"Content-Length: {len(payload)}\r\n\r\n{payload}"
    ).encode("utf-8")
    response = _request(raw)
    assert b"200 OK" in response
    assert b"started" in response
