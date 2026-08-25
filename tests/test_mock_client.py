"""Tests for MockClient (TASK-2)."""

from agent_bridge.constants import DEFAULT_STOP_WORD
from agent_bridge.providers.mock_client import MockClient


def test_mock_client_returns_configured_responses():
    client = MockClient(responses=["Mock reply 1", f"Mock final\n{DEFAULT_STOP_WORD}"])
    assert client.send("Hello") == "Mock reply 1"
    assert client.send("Continue") == f"Mock final\n{DEFAULT_STOP_WORD}"


def test_mock_client_auto_generates_and_terminates():
    client = MockClient(auto_stop_round=2, stop_word=DEFAULT_STOP_WORD)
    r1 = client.send("Start")
    assert "Mock response round 1" in r1
    assert DEFAULT_STOP_WORD not in r1

    r2 = client.send("Next")
    assert DEFAULT_STOP_WORD in r2
