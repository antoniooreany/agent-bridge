"""Antigravity CLI Adapter."""

from typing import Any, Callable, Optional
from origin_bridge.exceptions import AdapterError


def _default_runner(message: str) -> Any:
    """Default runner attempting to use installed agy bridge or local CLI."""
    try:
        from agy_headless_bridge import agy_headless
        return agy_headless(message)
    except ImportError as exc:
        raise AdapterError(
            "agy_headless_bridge is not installed. Please provide a custom runner or install the package."
        ) from exc
    except Exception as exc:
        raise AdapterError(f"Antigravity CLI runner execution failed: {exc}") from exc


def _extract_text(raw_response: Any) -> str:
    """Extracts text from various response shapes or raises AdapterError."""
    if isinstance(raw_response, str):
        return raw_response
    if hasattr(raw_response, "text") and isinstance(raw_response.text, str):
        return raw_response.text
    raise AdapterError(
        f"Unrecognized response shape: expected str or object with 'text' attribute, got {type(raw_response).__name__}"
    )


class AntigravityAdapter:
    """Adapter for communicating with Antigravity CLI."""

    def __init__(self, runner: Optional[Callable[[str], Any]] = None):
        self._runner = runner or _default_runner

    def send(self, message: str) -> str:
        """Sends a message to Antigravity CLI and returns the normalized string response."""
        try:
            raw_response = self._runner(message)
        except AdapterError:
            raise
        except Exception as exc:
            raise AdapterError(f"Antigravity adapter failed: {exc}") from exc

        return _extract_text(raw_response)
