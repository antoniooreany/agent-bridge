"""Tests for BridgeLoop core orchestration with telemetry events."""

from typing import List
from agent_bridge.bridge_loop import BridgeLoop, LoopResult
from agent_bridge.constants import DEFAULT_STOP_WORD


class FakeAdapter:
    def __init__(self, responses: List[str]):
        self.responses = list(responses)
        self.received_messages: List[str] = []

    def send(self, message: str) -> str:
        self.received_messages.append(message)
        if self.responses:
            return self.responses.pop(0)
        return "Default fake response"

        def send_with_status(self, message: str, status: str) -> str:
            """Mock adapter that returns response with status tracking."""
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
    assert len(res.events) == 1
    assert res.events[0].sender == "ANTIGRAVITY CLI"


def test_stop_marker_must_be_on_last_line():
    agy = FakeAdapter([
        f"Thinking about {DEFAULT_STOP_WORD} but not done yet\nWorking on step 2",
        f"All tasks verified\n{DEFAULT_STOP_WORD}"
    ])
    ai = FakeAdapter(["AI response 1"])

    loop = BridgeLoop(antigravity_adapter=agy, perplexity_adapter=ai, max_rounds=6)
    res = loop.run("Start task", first_turn="antigravity")

    assert res.total_rounds == 3
    assert res.stopped_by_stop_word is True
    assert len(res.events) == 3


def test_loop_stops_on_max_rounds():
    agy = FakeAdapter(["Agy 1", "Agy 2", "Agy 3", "Agy 4"])
    ai = FakeAdapter(["AI 1", "AI 2", "AI 3", "AI 4"])

    loop = BridgeLoop(antigravity_adapter=agy, perplexity_adapter=ai, max_rounds=4)
    res = loop.run("Start", first_turn="antigravity")

    assert res.total_rounds == 4
    assert res.stopped_by_stop_word is False
    assert res.max_rounds_reached is True


# Regression coverage for the UI bug where the worker side of the chat stream
# was hardcoded to "ANTIGRAVITY CLI" regardless of the selected worker_cli.
# See ui/server.py:_WORKER_DISPLAY_LABELS for the expected mapping.

WORKER_LABEL_CASES = [
    ("antigravity", "ANTIGRAVITY CLI"),
    ("claude", "CLAUDE CODE CLI"),
    ("copilot", "COPILOT CLI"),
    ("aider", "AIDER CLI"),
    ("llm", "LLM CLI"),
    ("custom", "CUSTOM CLI"),
]


def _two_round_responses() -> list:
    # Two rounds of mock exchanges: round 1 by worker, round 2 by AI,
    # neither emits the stop marker (so the loop runs exactly 2 rounds).
    return [
        "Worker round 1 reply (no stop marker)",
        "AI round 2 reply (no stop marker)",
    ]


def test_default_worker_label_remains_antigravity_for_backward_compat():
    """If worker_label is not provided, the historical default must still apply."""
    agy = FakeAdapter(_two_round_responses())
    ai = FakeAdapter([])
    loop = BridgeLoop(antigravity_adapter=agy, perplexity_adapter=ai, max_rounds=2)
    res = loop.run("ping", first_turn="antigravity")
    assert res.total_rounds == 2
    assert res.events[0].sender == "ANTIGRAVITY CLI"
    assert res.events[0].receiver.startswith("AI PROVIDER")


def test_worker_label_propagates_into_sender_field():
    """The worker_label constructor arg must replace the hardcoded ANTIGRAVITY CLI."""
    agy = FakeAdapter(_two_round_responses())
    ai = FakeAdapter([])
    loop = BridgeLoop(
        antigravity_adapter=agy,
        perplexity_adapter=ai,
        max_rounds=2,
        worker_label="CLAUDE CODE CLI",
        provider_name="GEMINI (gemini-3-flash-preview)",
    )
    res = loop.run("ping", first_turn="antigravity")

    # First round: worker sends, AI receives
    assert res.events[0].sender == "CLAUDE CODE CLI"
    assert res.events[0].receiver == "GEMINI (GEMINI-3-FLASH-PREVIEW)"
    # Second round: AI sends, worker receives
    assert res.events[1].sender == "GEMINI (GEMINI-3-FLASH-PREVIEW)"
    assert res.events[1].receiver == "CLAUDE CODE CLI"

    # Regression guard: the hardcoded label must never leak through.
    for ev in res.events:
        assert "ANTIGRAVITY" not in ev.sender, (
            f"Hardcoded ANTIGRAVITY CLI leaked into sender: {ev.sender!r}"
        )


def test_all_six_worker_dropdown_values_produce_unique_labels():
    """For each of the 6 dropdown values, the worker side must use its own label."""
    for cli_value, expected_label in WORKER_LABEL_CASES:
        agy = FakeAdapter(_two_round_responses())
        ai = FakeAdapter([])
        loop = BridgeLoop(
            antigravity_adapter=agy,
            perplexity_adapter=ai,
            max_rounds=1,
            worker_label=expected_label,
            provider_name="MOCK (mock-agent-v1)",
        )
        res = loop.run("ping", first_turn="antigravity")

        assert res.events[0].sender == expected_label, (
            f"worker_cli={cli_value!r} produced sender={res.events[0].sender!r}, "
            f"expected {expected_label!r}"
        )
        # The opposite side uses the provider label, never the worker label.
        assert res.events[0].receiver == "MOCK (MOCK-AGENT-V1)"


def test_worker_label_swap_persists_across_full_conversation():
    """Across multiple rounds, sender/receiver labels alternate correctly."""
    agy = FakeAdapter([
        "Worker round 1",
        "Worker round 2",
    ])
    ai = FakeAdapter([
        "AI round 1",
        "AI round 2",
    ])
    loop = BridgeLoop(
        antigravity_adapter=agy,
        perplexity_adapter=ai,
        max_rounds=4,
        worker_label="AIDER CLI",
        provider_name="OPENAI (gpt-4o)",
    )
    res = loop.run("ping", first_turn="antigravity")

    assert len(res.events) == 4
    assert res.events[0].sender == "AIDER CLI"
    assert res.events[0].receiver == "OPENAI (GPT-4O)"
    assert res.events[1].sender == "OPENAI (GPT-4O)"
    assert res.events[1].receiver == "AIDER CLI"
    assert res.events[2].sender == "AIDER CLI"
    assert res.events[2].receiver == "OPENAI (GPT-4O)"
    assert res.events[3].sender == "OPENAI (GPT-4O)"
    assert res.events[3].receiver == "AIDER CLI"


def test_timeout_terminates_loop_without_forwarding_to_next_agent():
    """Test that timeout stops the loop and doesn't forward to next agent."""
    # Mock Antigravity adapter to return timeout status
    agy = FakeAdapter([])
    # Set up adapter with timeout status by mocking the last_status property
    class MockAntigravityAdapter:
        def __init__(self):
            self._last_status = "timeout"
            
        @property
        def last_status(self):
            return self._last_status
            
        def send(self, message: str) -> str:
            # Return partial output without stub (simulating timeout)
            return "Partial output from Antigravity CLI"
    
    # Mock perplexity adapter to return normal response (should not be reached)
    ai = FakeAdapter(["AI response"])
    
    # Create loop with max_rounds=3 to ensure it would normally continue
    loop = BridgeLoop(
        antigravity_adapter=MockAntigravityAdapter(),
        perplexity_adapter=ai,
        max_rounds=3,
        worker_label="ANTIGRAVITY CLI",
    )
    
    # Run the loop - it should stop after 1 round due to timeout
    res = loop.run("initial prompt", first_turn="antigravity")
    
    # Verify timeout termination
    assert res.stopped_by_timeout is True  # New status check
    assert res.stopped_by_stop_word is False
    assert res.max_rounds_reached is False
    assert res.total_rounds == 1  # Should only complete 1 round before timeout
    assert len(res.events) == 1  # Only one event recorded
    assert res.events[0].sender == "ANTIGRAVITY CLI"
    assert res.events[0].received_message == "Partial output from Antigravity CLI"
    
    # Verify that the next agent was NOT called (no second round)
    # Since we're testing the internal state, we can verify by checking that 
    # the perplexity adapter's send method was not called a second time
    # But since our mock doesn't track calls, we'll check that we only have 1 event
    assert len(res.events) == 1