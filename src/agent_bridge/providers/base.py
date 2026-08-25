"""Base interfaces for external AI providers."""

from typing import Protocol


class ProviderClientProtocol(Protocol):
    """Protocol representing any provider client capable of sending a message."""

    def send(self, message: str) -> str:
        """Sends a message and returns the response string."""
        ...
