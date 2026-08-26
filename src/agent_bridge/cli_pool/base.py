"""Base class and common utilities for CLI execution runners with live heartbeat streaming."""

from datetime import datetime
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
from typing import Callable, List, Optional
from agent_bridge.exceptions import AdapterError

# Windows process creation flags
CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


class BaseCliRunner:
    """Abstract base runner for executing command-line agent tools with live streaming & heartbeats."""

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
        clean_env["POWERSHELL_TELEMETRY_OPTOUT"] = "1"
        clean_env["DOTNET_CLI_TELEMETRY_OPTOUT"] = "1"

        def _log(msg: str):
            if effective_cb:
                timestamp = datetime.now().strftime("%H:%M:%S")
                effective_cb(f"[{timestamp}] {msg}")

        _log(f"🚀 Launching {self.cli_type.upper()} CLI in: {effective_cwd}")
        _log(f"📋 Command: {' '.join(cmd[:3])} ... (timeout: {self.timeout_seconds}s)")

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
                creationflags=CREATE_NO_WINDOW,
            )
        except FileNotFoundError as exc:
            _log(f"❌ Executable not found: {exc}")
            raise AdapterError(f"CLI executable not found for '{self.cli_type}': {exc}") from exc
        except Exception as exc:
            _log(f"❌ Failed to spawn process: {exc}")
            raise AdapterError(f"Failed to start CLI process '{self.cli_type}': {exc}") from exc

        _log(f"🟢 Process active (PID: {proc.pid}). Awaiting output...")

        output_lines: List[str] = []
        out_queue: queue.Queue = queue.Queue()
        done_flag = threading.Event()

        def _reader_thread():
            try:
                for line in iter(proc.stdout.readline, ""):
                    out_queue.put(line)
                proc.stdout.close()
            finally:
                done_flag.set()

        t = threading.Thread(target=_reader_thread, daemon=True)
        t.start()

        start_time = time.time()
        last_heartbeat = start_time

        while not done_flag.is_set() or not out_queue.empty():
            try:
                line = out_queue.get(timeout=0.5)
                stripped = line.rstrip("\r\n")
                if stripped:
                    output_lines.append(stripped)
                    if effective_cb:
                        effective_cb(stripped)
                last_heartbeat = time.time()
            except queue.Empty:
                pass

            now = time.time()
            elapsed = now - start_time
            if elapsed > self.timeout_seconds:
                proc.kill()
                _log(f"⏱ Timeout expired after {elapsed:.1f}s")
                raise AdapterError(f"CLI execution timed out ({self.timeout_seconds}s): {' '.join(cmd)}")

            # Emit periodic heartbeat if quiet for > 3 seconds
            if (now - last_heartbeat) >= 3.0 and not done_flag.is_set():
                _log(f"⏳ [{self.cli_type.upper()}] Thinking / Analyzing workspace (elapsed: {elapsed:.1f}s, PID: {proc.pid})...")
                last_heartbeat = now

        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()

        total_duration = time.time() - start_time
        _log(f"✓ {self.cli_type.upper()} finished in {total_duration:.2f}s (Exit code: {proc.returncode}, {len(output_lines)} lines)")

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
