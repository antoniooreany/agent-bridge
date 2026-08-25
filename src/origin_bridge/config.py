"""Configuration loader for Origin Bridge."""

import os
from dataclasses import dataclass
from origin_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_MAX_ROUNDS,
    DEFAULT_PERPLEXITY_MODEL,
    DEFAULT_ROUND_DELAY_SECONDS,
    DEFAULT_STOP_WORD,
)
from origin_bridge.exceptions import ConfigError


@dataclass(frozen=True)
class BridgeConfig:
    """Immutable bridge configuration settings."""

    api_key: str
    model: str = DEFAULT_PERPLEXITY_MODEL
    stop_word: str = DEFAULT_STOP_WORD
    max_rounds: int = DEFAULT_MAX_ROUNDS
    round_delay_seconds: float = DEFAULT_ROUND_DELAY_SECONDS
    timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS

    @classmethod
    def load_from_env(cls) -> "BridgeConfig":
        """Loads and validates configuration from environment variables."""
        api_key = os.environ.get("PERPLEXITY_API_KEY")
        if not api_key:
            raise ConfigError(
                "Environment variable PERPLEXITY_API_KEY is required but was not found."
            )

        stop_word = os.environ.get("BRIDGE_STOP_WORD", DEFAULT_STOP_WORD)
        model = os.environ.get("BRIDGE_MODEL", DEFAULT_PERPLEXITY_MODEL)

        max_rounds_str = os.environ.get("BRIDGE_MAX_ROUNDS")
        max_rounds = int(max_rounds_str) if max_rounds_str is not None else DEFAULT_MAX_ROUNDS

        delay_str = os.environ.get("BRIDGE_ROUND_DELAY_SECONDS")
        round_delay = float(delay_str) if delay_str is not None else DEFAULT_ROUND_DELAY_SECONDS

        timeout_str = os.environ.get("BRIDGE_TIMEOUT_SECONDS")
        timeout = float(timeout_str) if timeout_str is not None else DEFAULT_HTTP_TIMEOUT_SECONDS

        return cls(
            api_key=api_key,
            model=model,
            stop_word=stop_word,
            max_rounds=max_rounds,
            round_delay_seconds=round_delay,
            timeout_seconds=timeout,
        )
