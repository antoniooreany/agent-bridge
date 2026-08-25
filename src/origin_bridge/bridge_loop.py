"""Bridge Loop Orchestrator."""

import time
from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional, Tuple
from origin_bridge.constants import (
    DEFAULT_MAX_ROUNDS,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
)
from origin_bridge.exceptions import AdapterError


@dataclass(frozen=True)
class LoopResult:
    """Encapsulates the outcome of a bridge loop execution."""

    final_message: str
    total_rounds: int
    stopped_by_stop_word: bool
    max_rounds_reached: bool
    history: List[Tuple[int, str, str, str]] = field(default_factory=list)


class BridgeLoop:
    """Orchestrates bi-directional message forwarding between Antigravity and Perplexity."""

    def __init__(
        self,
        antigravity_adapter: Any,
        perplexity_adapter: Any,
        stop_word: str = DEFAULT_STOP_WORD,
        max_rounds: int = DEFAULT_MAX_ROUNDS,
        round_delay_seconds: float = DEFAULT_ROUND_DELAY_SECONDS,
        progress_callback: Optional[Callable[[int, str, str, str], None]] = None,
    ):
        self._agy = antigravity_adapter
        self._pplx = perplexity_adapter
        self._stop_word = stop_word
        self._max_rounds = max_rounds
        self._round_delay_seconds = round_delay_seconds
        self._progress_callback = progress_callback

    def run(
        self,
        initial_prompt: str,
        first_turn: str = "antigravity",
    ) -> LoopResult:
        """Executes the bridge loop until stop_word is detected or max_rounds is reached."""
        current_message = initial_prompt
        current_party = first_turn.lower()
        history: List[Tuple[int, str, str, str]] = []

        for round_idx in range(1, self._max_rounds + 1):
            sent_message = current_message
            adapter = self._agy if current_party == "antigravity" else self._pplx

            try:
                response_text = adapter.send(sent_message)
            except Exception as exc:
                raise AdapterError(f"[{current_party}] communication failed: {exc}") from exc

            history.append((round_idx, current_party, sent_message, response_text))

            if self._progress_callback is not None:
                self._progress_callback(round_idx, current_party, sent_message, response_text)

            # Case-sensitive check for the exact stop word
            if self._stop_word in response_text:
                return LoopResult(
                    final_message=response_text,
                    total_rounds=round_idx,
                    stopped_by_stop_word=True,
                    max_rounds_reached=False,
                    history=history,
                )

            current_message = response_text
            current_party = "perplexity" if current_party == "antigravity" else "antigravity"

            if round_idx < self._max_rounds and self._round_delay_seconds > 0:
                time.sleep(self._round_delay_seconds)

        return LoopResult(
            final_message=current_message,
            total_rounds=self._max_rounds,
            stopped_by_stop_word=False,
            max_rounds_reached=True,
            history=history,
        )
