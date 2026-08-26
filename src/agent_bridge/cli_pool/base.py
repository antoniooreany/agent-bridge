"""Base class and common utilities for CLI execution runners."""

import os
import shutil
import subprocess
from typing import Callable, List, Optional
from agent_bridge.exceptions import AdapterError


class BaseCliRunner:
    """Abstract base runner for executing command-line agent tools with live streaming."""

    def __init__(
        self,
        cli_type: str,
        timeout_seconds: float = 600.0,
        stream_cb: Optional[Callable[[str], None]] = None,
    ):
        self.cli_type = cli_type
        self.timeout_seconds = timeout_seconds
        self.stream_cb = stream_cb

    def _execute_command(
        self,
        cmd: List[str],
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        effective_cb = stream_cb or self.stream_cb
        effective_cwd = project_dir or os.getcwd()

        clean_env = os.environ.copy()
        clean_env["TERM"] = "dumb"
        clean_env["CI"] = "1"
        clean_env["NO_COLOR"] = "1"
        clean_env["PYTHONUNBUFFERED"] = "1"

        try:
            proc = subprocess.Popen(
                cmd,
                cwd=effective_cwd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=clean_env,
                shell=False,
            )
        except FileNotFoundError as exc:
            raise AdapterError(f"CLI executable not found for '{self.cli_type}': {exc}") from exc
        except Exception as exc:
            raise AdapterError(f"Failed to start CLI process '{self.cli_type}': {exc}") from exc

        output_lines: List[str] = []
        try:
            for line in iter(proc.stdout.readline, ""):
                stripped = line.rstrip("\r\n")
                if stripped:
                    output_lines.append(stripped)
                    if effective_cb:
                        effective_cb(stripped)
            proc.stdout.close()
            proc.wait(timeout=self.timeout_seconds)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise AdapterError(f"CLI execution timed out ({self.timeout_seconds}s): {' '.join(cmd)}")

        if proc.returncode != 0 and not output_lines:
            raise AdapterError(f"CLI process '{self.cli_type}' failed with exit code {proc.returncode}")

        return "\n".join(output_lines)

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        raise NotImplementedError
