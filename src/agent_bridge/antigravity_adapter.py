"""Antigravity CLI Adapter."""

import os
import shutil
import subprocess
from typing import Any, Callable, Optional
from agent_bridge.exceptions import AdapterError


def find_agy_executable() -> Optional[str]:
    """Locates the agy CLI binary on the system."""
    path_from_shutil = shutil.which("agy") or shutil.which("agy.exe")
    if path_from_shutil:
        return path_from_shutil

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        cand = os.path.join(local_app_data, "agy", "bin", "agy.exe")
        if os.path.isfile(cand):
            return cand

    home = os.path.expanduser("~")
    cand_home = os.path.join(home, "AppData", "Local", "agy", "bin", "agy.exe")
    if os.path.isfile(cand_home):
        return cand_home

    return None


def _default_runner(message: str) -> str:
    """Executes the prompt using the local agy CLI binary."""
    agy_path = find_agy_executable()
    if not agy_path:
        raise AdapterError(
            "Antigravity CLI ('agy') binary was not found in PATH or standard installation directory. "
            "Please ensure Antigravity CLI is installed or provide a custom runner."
        )

    cmd = [agy_path, "-p", message, "--dangerously-skip-permissions"]

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
    except subprocess.TimeoutExpired as exc:
        raise AdapterError(f"Antigravity CLI execution timed out: {exc}") from exc
    except Exception as exc:
        raise AdapterError(f"Failed to spawn Antigravity CLI process: {exc}") from exc

    if proc.returncode != 0:
        err_msg = proc.stderr.strip() if proc.stderr else proc.stdout.strip()
        raise AdapterError(f"Antigravity CLI exited with code {proc.returncode}: {err_msg}")

    return proc.stdout.strip()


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
