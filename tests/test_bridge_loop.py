"""Tests for BridgeLoop core orchestration (TASK-6 to TASK-10)."""

from typing import List
import pytest
from origin_bridge.bridge_loop import BridgeLoop, LoopResult
from origin_bridge.exceptions import AdapterError


class FakeAdapter:
    def __init__(self, responses: List[str]):
        self.responses = list(responses)
        self.received_messages: List[str] = []

    def send(self, message: str) -> str:
        self.received_messages.append(message)
        if self.responses:
            return self.responses.pop(0)
        return "Default fake response"


class FailingAdapter:
    def send(self, message: str) -> str:
        raise AdapterError("Network down or process exited")


# TASK-6: Requirements 1 & 2 (Initiation & Message Forwarding)
def test_initial_message_sent_to_specified_first_side():
    agy_adapter = FakeAdapter(["Agy response 1 ЗАВершено"])
    pplx_adapter = FakeAdapter([])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
    )
    result = loop.run(initial_prompt="Initial user prompt", first_turn="antigravity")

    assert agy_adapter.received_messages == ["Initial user prompt"]
    assert pplx_adapter.received_messages == []
    assert result.stopped_by_stop_word is True
    assert result.final_message == "Agy response 1 ЗАВершено"


def test_response_from_first_side_forwarded_verbatim_to_second_side():
    agy_adapter = FakeAdapter(["Agy answer 1"])
    pplx_adapter = FakeAdapter(["Perplexity answer 1 ЗАВершено"])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
    )
    result = loop.run(initial_prompt="Start prompt", first_turn="antigravity")

    assert agy_adapter.received_messages == ["Start prompt"]
    assert pplx_adapter.received_messages == ["Agy answer 1"]
    assert result.final_message == "Perplexity answer 1 ЗАВершено"
    assert result.total_rounds == 2


def test_roles_alternate_each_round():
    agy_adapter = FakeAdapter(["Agy 1", "Agy 2 ЗАВершено"])
    pplx_adapter = FakeAdapter(["Perplexity 1"])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
    )
    result = loop.run(initial_prompt="Start", first_turn="antigravity")

    assert agy_adapter.received_messages == ["Start", "Perplexity 1"]
    assert pplx_adapter.received_messages == ["Agy 1"]
    assert result.total_rounds == 3


# TASK-7: Requirement 3 (Exact Case-Sensitive Stop Word)
def test_loop_stops_immediately_when_response_contains_exact_stop_word():
    agy_adapter = FakeAdapter(["Work done: ЗАВершено. Done!"])
    pplx_adapter = FakeAdapter(["Should not be called"])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
    )
    result = loop.run(initial_prompt="Task", first_turn="antigravity")

    assert result.stopped_by_stop_word is True
    assert result.final_message == "Work done: ЗАВершено. Done!"
    assert result.total_rounds == 1
    assert pplx_adapter.received_messages == []


def test_case_mismatches_do_not_trigger_stop():
    # 'завершено' or 'ЗАВЕРШЕНО' must not trigger stop when stop_word is 'ЗАВершено'
    agy_adapter = FakeAdapter(["All done завершено", "Final ЗАВершено"])
    pplx_adapter = FakeAdapter(["All done ЗАВЕРШЕНО"])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
    )
    result = loop.run(initial_prompt="Task", first_turn="antigravity")

    assert result.total_rounds == 3
    assert result.stopped_by_stop_word is True
    assert result.final_message == "Final ЗАВершено"


# TASK-8: Requirement 4 (Max Rounds Ceiling)
def test_loop_stops_after_max_rounds_without_stop_word():
    agy_adapter = FakeAdapter(["Agy 1", "Agy 2", "Agy 3"])
    pplx_adapter = FakeAdapter(["Pplx 1", "Pplx 2", "Pplx 3"])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=4,
    )
    result = loop.run(initial_prompt="Task", first_turn="antigravity")

    assert result.total_rounds == 4
    assert result.stopped_by_stop_word is False
    assert result.max_rounds_reached is True
    assert result.final_message == "Pplx 2"


# TASK-9: Requirement 5 (Progress Visibility Callback)
def test_progress_callback_invoked_on_each_round():
    progress_events = []

    def on_progress(round_idx: int, active_party: str, sent_msg: str, received_msg: str):
        progress_events.append((round_idx, active_party, sent_msg, received_msg))

    agy_adapter = FakeAdapter(["Agy answer ЗАВершено"])
    pplx_adapter = FakeAdapter([])

    loop = BridgeLoop(
        antigravity_adapter=agy_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
        progress_callback=on_progress,
    )
    loop.run(initial_prompt="Start question", first_turn="antigravity")

    assert len(progress_events) == 1
    assert progress_events[0] == (1, "antigravity", "Start question", "Agy answer ЗАВершено")


# TASK-10: Requirement 6 (AdapterError Handling - Fast Fail)
def test_loop_stops_immediately_on_adapter_error_no_retry():
    failing_adapter = FailingAdapter()
    pplx_adapter = FakeAdapter(["Pplx answer"])

    loop = BridgeLoop(
        antigravity_adapter=failing_adapter,
        perplexity_adapter=pplx_adapter,
        stop_word="ЗАВершено",
        max_rounds=5,
    )

    with pytest.raises(AdapterError) as exc_info:
        loop.run(initial_prompt="Start question", first_turn="antigravity")

    assert "antigravity" in str(exc_info.value).lower()
    assert "Network down or process exited" in str(exc_info.value)
    assert pplx_adapter.received_messages == []
