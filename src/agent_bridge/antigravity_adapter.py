"""Antigravity CLI Adapter with Live Process Streaming and Project Context."""

import inspect
import os
import shutil
import subprocess
import threading
import time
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


def _default_runner(
    message: str,
    project_dir: Optional[str] = None,
    stream_cb: Optional[Callable[[str], None]] = None,
) -> str:
    """Executes the prompt using the local agy CLI binary with live streaming and safe stdin handling."""
    agy_path = find_agy_executable()
    if not agy_path:
        raise AdapterError(
            "Antigravity CLI ('agy') binary was not found in PATH or standard installation directory. "
            "Please ensure Antigravity CLI is installed."
        )

    target_cwd = project_dir if (project_dir and os.path.isdir(project_dir)) else os.getcwd()
    cmd = [
        agy_path,
        "--print",
        message,
        "--dangerously-skip-permissions",
        "--disable-slash-commands",
        "--effort", "low",
        "--output-format", "text",
    ]

    if project_dir and os.path.isdir(project_dir):
        cmd.extend(["--add-dir", project_dir])

    clean_env = dict(os.environ)
    clean_env["TERM"] = "dumb"
    clean_env["CI"] = "1"
    clean_env["NO_COLOR"] = "1"

    stdout_lines = []
    stderr_lines = []

    try:
        proc = subprocess.Popen(
            cmd,
            cwd=target_cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            stdin=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=clean_env,
        )

        # Close stdin immediately so agy never hangs on interactive user input
        if proc.stdin:
            try:
                proc.stdin.close()
            except Exception:
                pass

        def read_stdout():
            for line in iter(proc.stdout.readline, ""):
                stdout_lines.append(line)
                if stream_cb and line.strip():
                    stream_cb(line.strip())

        def read_stderr():
            for line in iter(proc.stderr.readline, ""):
                stderr_lines.append(line)
                if stream_cb and line.strip():
                    stream_cb(f"[stderr] {line.strip()}")

        t_out = threading.Thread(target=read_stdout, daemon=True)
        t_err = threading.Thread(target=read_stderr, daemon=True)
        t_out.start()
        t_err.start()

        # Wait with 120s timeout
        start_time = time.time()
        timeout = 180
        while proc.poll() is None:
            if time.time() - start_time > timeout:
                proc.kill()
                raise subprocess.TimeoutExpired(cmd, timeout)
            time.sleep(0.2)

        t_out.join(timeout=2)
        t_err.join(timeout=2)

    except subprocess.TimeoutExpired as exc:
        raise AdapterError(f"Antigravity CLI execution timed out in {target_cwd}: {exc}") from exc
    except Exception as exc:
        raise AdapterError(f"Failed to spawn Antigravity CLI process: {exc}") from exc

    full_stdout = "".join(stdout_lines).strip()
    full_stderr = "".join(stderr_lines).strip()

    if proc.returncode != 0 and not full_stdout:
        err_msg = full_stderr if full_stderr else f"Exit code {proc.returncode}"
        raise AdapterError(f"Antigravity CLI exited with code {proc.returncode}: {err_msg}")

    return full_stdout or full_stderr or "Empty response received from Antigravity CLI."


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
    """Adapter for communicating with Antigravity CLI within a target project context."""

    def __init__(
        self,
        runner: Optional[Callable[..., Any]] = None,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ):
        self._runner = runner or _default_runner
        self._project_dir = project_dir
        self._stream_cb = stream_cb

    @property
    def project_dir(self) -> Optional[str]:
        return self._project_dir

    def send(self, message: str) -> str:
        """Sends a message to Antigravity CLI and returns the normalized string response."""
        try:
            sig = inspect.signature(self._runner)
            kwargs = {}
            if "project_dir" in sig.parameters:
                kwargs["project_dir"] = self._project_dir
            if "stream_cb" in sig.parameters:
                kwargs["stream_cb"] = self._stream_cb

            if kwargs:
                raw_response = self._runner(message, **kwargs)
            else:
                raw_response = self._runner(message)
        except AdapterError:
            raise
        except Exception as exc:
            raise AdapterError(f"Antigravity adapter failed: {exc}") from exc

        return _extract_text(raw_response)
