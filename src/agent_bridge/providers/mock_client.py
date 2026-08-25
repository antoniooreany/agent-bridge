"""Mock Client for zero-key local testing and dry runs."""

from typing import List, Optional
from agent_bridge.constants import DEFAULT_MOCK_MODEL, DEFAULT_STOP_WORD


class MockClient:
    """Simulates AI responses without making network requests."""

    def __init__(
        self,
        responses: Optional[List[str]] = None,
        auto_stop_round: int = 3,
        stop_word: str = DEFAULT_STOP_WORD,
        model: str = DEFAULT_MOCK_MODEL,
    ):
        self._responses = list(responses) if responses is not None else []
        self._auto_stop_round = auto_stop_round
        self._stop_word = stop_word
        self._model = model
        self._current_call_count = 0

    def send(self, message: str) -> str:
        """Returns the next scripted response or generates an automatic simulated reply."""
        self._current_call_count += 1

        if self._responses:
            return self._responses.pop(0)

        if self._current_call_count >= self._auto_stop_round:
            return (
                f"[MockAI:{self._model}] Task verification complete and all constraints met.\n"
                f"{self._stop_word}"
            )

        return (
            f"[MockAI:{self._model}] Analyzing prompt: '{message[:50]}...'. "
            f"Mock response round {self._current_call_count}. Ready for next iteration."
        )
