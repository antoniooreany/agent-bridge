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


@dataclass(frozen=True)
class LoopResult:
    """Encapsulates the outcome of a bridge loop execution."""

    final_message: str
    total_rounds: int
    stopped_by_stop_word: bool
    max_rounds_reached: bool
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
    ) -> LoopResult:
        """Executes the bridge loop until stop_word is detected or max_rounds is reached."""
        current_message = initial_prompt
        current_party = first_turn.lower()
        events: List[LoopEvent] = []

        agy_label = self._worker_label
        ai_label = self._provider_name.upper()

        for round_idx in range(1, self._max_rounds + 1):
            sent_message = current_message
            is_agy_turn = (current_party == "antigravity")

            sender_name = agy_label if is_agy_turn else ai_label
            receiver_name = ai_label if is_agy_turn else agy_label
            adapter = self._agy if is_agy_turn else self._provider

            if self._on_turn_start is not None:
                self._on_turn_start(round_idx, sender_name, receiver_name)

            start_time = time.time()
            try:
                response_text = adapter.send(sent_message)
            except Exception as exc:
                raise AdapterError(f"[{sender_name}] communication failed: {exc}") from exc

            duration = round(time.time() - start_time, 2)
            timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            event = LoopEvent(
                round_idx=round_idx,
                sender=sender_name,
                receiver=receiver_name,
                sent_message=sent_message,
                received_message=response_text,
                timestamp=timestamp_str,
                duration_seconds=duration,
            )
            events.append(event)

            if self._progress_callback is not None:
                self._progress_callback(event)

            # Robust stop condition check: marker on the last non-empty line
            if is_stop_condition_met(response_text, self._stop_word):
                return LoopResult(
                    final_message=response_text,
                    total_rounds=round_idx,
                    stopped_by_stop_word=True,
                    max_rounds_reached=False,
                    events=events,
                )

            current_message = response_text
            current_party = "ai" if is_agy_turn else "antigravity"

            if round_idx < self._max_rounds and self._round_delay_seconds > 0:
                time.sleep(self._round_delay_seconds)

        return LoopResult(
            final_message=current_message,
            total_rounds=self._max_rounds,
            stopped_by_stop_word=False,
            max_rounds_reached=True,
            events=events,
        )
