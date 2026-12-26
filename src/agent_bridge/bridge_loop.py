"""Bridge Loop Orchestrator with Structured Telemetry."""

from dataclasses import dataclass, field
from datetime import datetime
import time
from typing import Any, Callable, List, Optional, Tuple
from agent_bridge.constants import (
    DEFAULT_MAX_ROUNDS,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
)
from agent_bridge.exceptions import AdapterError, ProviderError
from agent_bridge.logging_setup import get_logger

_LOG = get_logger("bridge_loop")


def _read_adapter_telemetry(adapter: Any) -> Tuple[Optional[int], str, Optional[List[str]]]:
    return (
        getattr(adapter, "last_exit_code", None),
        getattr(adapter, "last_stderr", "") or "",
        getattr(adapter, "last_command", None),
    )


@dataclass(frozen=True)
class LoopEvent:
    """Structured telemetry data for a single round event."""

    round_idx: int
    sender: str
    receiver: str
    sent_message: str
    received_message: str
    timestamp: str
    duration_seconds: float
    exit_code: Optional[int] = None
    stderr: str = ""
    command: Optional[List[str]] = None


@dataclass(frozen=True)
class LoopResult:
    """Encapsulates the outcome of a bridge loop execution."""

    final_message: str
    total_rounds: int
    stopped_by_stop_word: bool
    max_rounds_reached: bool
    stopped_by_timeout: bool  # New field to track timeout termination
    events: List[LoopEvent] = field(default_factory=list)

    @property
    def history(self) -> List[Tuple[int, str, str, str]]:
        """Backward-compatible tuple representation (round, sender, sent, received)."""
        return [
            (e.round_idx, e.sender.lower(), e.sent_message, e.received_message)
            for e in self.events
        ]


def is_stop_condition_met(text: str, stop_marker: str) -> bool:
    """Checks if the stop marker is present on the last non-empty line of the text."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return False
    last_line = lines[-1]
    return last_line == stop_marker or last_line.endswith(stop_marker)


class BridgeLoop:
    """Orchestrates bi-directional message forwarding between Antigravity and the AI Provider."""

    def __init__(
        self,
        antigravity_adapter: Any,
        perplexity_adapter: Any,
        stop_word: str = DEFAULT_STOP_WORD,
        max_rounds: int = DEFAULT_MAX_ROUNDS,
        round_delay_seconds: float = DEFAULT_ROUND_DELAY_SECONDS,
        progress_callback: Optional[Callable[[LoopEvent], None]] = None,
        on_turn_start: Optional[Callable[[int, str, str], None]] = None,
        provider_name: str = "AI Provider",
        worker_label: str = "ANTIGRAVITY CLI",
    ):
        self._agy = antigravity_adapter
        self._provider = perplexity_adapter
        self._stop_word = stop_word
        self._max_rounds = max_rounds
        self._round_delay_seconds = round_delay_seconds
        self._progress_callback = progress_callback
        self._on_turn_start = on_turn_start
        self._provider_name = provider_name
        self._worker_label = worker_label

    def run(
        self,
        initial_prompt: str,
        first_turn: str = "antigravity",
        max_rounds: Optional[int] = None,
    ) -> LoopResult:
        """Run the bridge loop and return a LoopResult."""
        rounds = max_rounds if max_rounds is not None else self._max_rounds

        if first_turn == "antigravity":
            sender_label = self._worker_label
            receiver_label = self._provider_name.upper()
            current_adapter = self._agy
            other_adapter = self._provider
        else:
            sender_label = self._provider_name.upper()
            receiver_label = self._worker_label
            current_adapter = self._provider
            other_adapter = self._agy

        events: List[LoopEvent] = []
        current_message = initial_prompt
        stopped_by_timeout = False
        stopped_by_stop_word = False
        max_rounds_reached = False
        total_rounds = 0

        for round_idx in range(1, rounds + 1):
            start_time = time.time()

            if self._on_turn_start:
                self._on_turn_start(round_idx, sender_label, receiver_label)

            received = current_adapter.send(current_message)
            duration = time.time() - start_time

            exit_code = getattr(current_adapter, "last_exit_code", None)
            stderr = getattr(current_adapter, "last_stderr", "") or ""
            command = getattr(current_adapter, "last_command", None)

            events.append(
                LoopEvent(
                    round_idx=round_idx,
                    sender=sender_label,
                    receiver=receiver_label,
                    sent_message=current_message,
                    received_message=received,
                    timestamp=datetime.now().isoformat(),
                    duration_seconds=duration,
                    exit_code=exit_code,
                    stderr=stderr,
                    command=command,
                )
            )

            if self._progress_callback is not None:
                self._progress_callback(events[-1])

            total_rounds = round_idx

            # If the adapter timed out, stop without forwarding to the next agent
            if getattr(current_adapter, "last_status", None) == "timeout":
                stopped_by_timeout = True
                break

            # Check stop marker on the received message
            if is_stop_condition_met(received, self._stop_word):
                stopped_by_stop_word = True
                break

            # Forward to the other side
            current_message = received
            current_adapter, other_adapter = other_adapter, current_adapter
            sender_label, receiver_label = receiver_label, sender_label

        if not stopped_by_timeout and not stopped_by_stop_word:
            max_rounds_reached = True

        return LoopResult(
            final_message=current_message,
            total_rounds=total_rounds,
            stopped_by_stop_word=stopped_by_stop_word,
            max_rounds_reached=max_rounds_reached,
            stopped_by_timeout=stopped_by_timeout,
            events=events,
        )