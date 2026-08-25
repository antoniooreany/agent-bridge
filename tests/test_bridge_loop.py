"""Tests for BridgeLoop core orchestration (v1.1 with [[BRIDGE_DONE]])."""

from typing import List
import pytest
from agent_bridge.bridge_loop import BridgeLoop, LoopResult
from agent_bridge.constants import DEFAULT_STOP_WORD
from agent_bridge.exceptions import AdapterError


class FakeAdapter:
    def __init__(self, responses: List[str]):
        self.responses = list(responses)
        self.received_messages: List[str] = []

    def send(self, message: str) -> str:
        self.received_messages.append(message)
        if self.responses:
            return self.responses.pop(0)
        return "Default fake response"


def test_initial_message_sent_to_first_side():
    agy = FakeAdapter([f"Response 1\n{DEFAULT_STOP_WORD}"])
    ai = FakeAdapter([])
    loop = BridgeLoop(antigravity_adapter=agy, perplexity_adapter=ai, max_rounds=6)
    res = loop.run("Task prompt", first_turn="antigravity")
    assert res.stopped_by_stop_word is True
    assert res.total_rounds == 1


def test_stop_marker_must_be_on_last_line():
    # Stop marker in the middle does not stop the loop
    agy = FakeAdapter([
        f"Thinking about {DEFAULT_STOP_WORD} but not done yet\nWorking on step 2",
        f"All tasks verified\n{DEFAULT_STOP_WORD}"
    ])
    ai = FakeAdapter(["AI response 1"])

    loop = BridgeLoop(antigravity_adapter=agy, perplexity_adapter=ai, max_rounds=6)
    res = loop.run("Start task", first_turn="antigravity")

    assert res.total_rounds == 3
    assert res.stopped_by_stop_word is True


def test_loop_stops_on_max_rounds():
    agy = FakeAdapter(["Agy 1", "Agy 2", "Agy 3", "Agy 4"])
    ai = FakeAdapter(["AI 1", "AI 2", "AI 3", "AI 4"])

    loop = BridgeLoop(antigravity_adapter=agy, perplexity_adapter=ai, max_rounds=4)
    res = loop.run("Start", first_turn="antigravity")

    assert res.total_rounds == 4
    assert res.stopped_by_stop_word is False
    assert res.max_rounds_reached is True
