"""Base class and common utilities for CLI execution runners with ConPTY/PTY terminal emulation."""

from datetime import datetime
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time
from typing import Callable, List, Optional
from agent_bridge.exceptions import AdapterError


def _normalize_pty_env(env):
    if env is None:
        return None
    return {str(k): str(v) for k, v in dict(env).items() if v is not None}


# Try importing winpty for Windows Pseudo-Terminal (ConPTY) support
try:
    import winpty
    HAS_WINPTY = True
except ImportError:
    HAS_WINPTY = False

CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0


def strip_ansi_codes(text: str) -> str:
    """Removes ANSI escape codes and terminal cursor manipulation sequences."""
    ansi_regex = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")
    cleaned = ansi_regex.sub("", text)
    # Remove terminal bell and change carriage return to newline for progress streaming
    cleaned = cleaned.replace("\x07", "").replace("\r", "\n")
    return cleaned


def is_mcp_or_noise_line(line: str) -> bool:
    """Filters out raw MCP server initialization banners from terminal output."""
    stripped = line.strip()
    if not stripped:
        return True
    if stripped.startswith("0;npm") or stripped.startswith("npm exec") or "exec @modelcontextprotocol" in stripped:
        return True
    if stripped.startswith("0;C:\\WINDOWS") or stripped.startswith("0;cmd.exe"):
        return True
    return False


class BaseCliRunner:
    """Abstract base runner for executing command-line agent tools with Pseudo-Terminal emulation."""

    def __init__(
        self,
        cli_type: str,
        timeout_seconds: float = 300.0,
        stream_cb: Optional[Callable[[str], None]] = None,
    ):
        self.cli_type = cli_type
        self.timeout_seconds = timeout_seconds
        self.last_exit_code = None
        self.last_stderr = ""
        self.stream_cb = stream_cb
        self.last_status = "success"  # New status field
        self.last_command = None

    def _execute_with_pty(
        self,
        cmd: List[str],
        cwd: str,
        effective_cb: Optional[Callable[[str], None]],
        log_fn: Callable[[str], None],
    ) -> str:
        """Executes CLI using native Windows ConPTY pseudo-console to avoid pipe deadlocks."""
        log_fn(f"🖥️ Spawning native ConPTY Pseudo-Terminal for {self.cli_type.upper()}...")
        start_time = time.time()

        try:
            import winpty
            env = os.environ.copy()
            log_fn(f"DEBUG winpty cmd list: {cmd}")
            # winpty handles lists properly on Windows and avoids FileNotFoundError for paths with spaces
            pty = winpty.PtyProcess.spawn(cmd, cwd=cwd, env=_normalize_pty_env(env), dimensions=(40, 140))
        except Exception as exc:
            log_fn(f"⚠️ ConPTY spawn failed ({exc}), falling back to Standard Subprocess...")
            return self._execute_with_subprocess(cmd, cwd, effective_cb, log_fn)

        log_fn(f"🟢 ConPTY process active. Reading live terminal output...")

        output_chunks: List[str] = []
        last_heartbeat = start_time
        clean_lines: List[str] = []

        import queue
        out_queue = queue.Queue()
        done_flag = threading.Event()

        def _read_pty():
            with open(os.path.join(cwd, "agent_bridge_pty.log"), "a", encoding="utf-8") as f:
                f.write(f"\n--- NEW RUN: {datetime.now()} ---\n")
                try:
                    while pty.isalive():
                        try:
                            data = pty.read(2048)
                            if data:
                                f.write(data)
                                f.flush()
                                out_queue.put(data)
                        except Exception:
                            break
                finally:
                    done_flag.set()

        t_reader = threading.Thread(target=_read_pty, daemon=True)
        t_reader.start()

        while not done_flag.is_set() or not out_queue.empty():
            try:
                data = out_queue.get(timeout=0.5)
                cleaned = strip_ansi_codes(data)
                output_chunks.append(cleaned)

                # Split by newline and stream meaningful lines
                for raw_line in cleaned.split("\n"):
                    l = raw_line.strip()
                    if l and not is_mcp_or_noise_line(l):
                        clean_lines.append(l)
                        if effective_cb:
                            effective_cb(l)
                last_heartbeat = time.time()
            except queue.Empty:
                pass

            now = time.time()
            elapsed = now - start_time
            if elapsed > self.timeout_seconds:
                try:
                    pty.terminate(force=True)
                except Exception:
                    pass
                log_fn(f"⏱ Timeout expired after {elapsed:.1f}s, passing the baton.")
                
                full_clean_text = "\n".join(clean_lines).strip()
                if not full_clean_text:
                    full_clean_text = strip_ansi_codes("".join(output_chunks)).strip()
                
                self.last_status = "timeout"  # New status tracking
                return full_clean_text  # No stub - just partial output

            if (now - last_heartbeat) >= 3.0 and pty.isalive():
                log_fn(f"⏳ [{self.cli_type.upper()}] Thinking / Analyzing workspace (elapsed: {elapsed:.1f}s)...")
                last_heartbeat = now

        total_duration = time.time() - start_time
        try:
            exit_code = pty.exitstatus
        except Exception:
            exit_code = -1
            
        log_fn(f"✓ {self.cli_type.upper()} finished via ConPTY in {total_duration:.2f}s (Exit code: {exit_code})")
        self.last_exit_code = exit_code
        self.last_status = "success"  # Mark as successful completion

        full_clean_text = "\n".join(clean_lines).strip()
        if not full_clean_text:
            # Fallback to full stripped output if filtered lines empty
            full_clean_text = strip_ansi_codes("".join(output_chunks)).strip()

        return full_clean_text

    def _execute_with_subprocess(
        self,
        cmd: List[str],
        cwd: str,
        effective_cb: Optional[Callable[[str], None]],
        log_fn: Callable[[str], None],
    ) -> str:
        """Standard subprocess runner fallback."""
        clean_env = os.environ.copy()
        clean_env["TERM"] = "dumb"
        clean_env["CI"] = "1"
        clean_env["NO_COLOR"] = "1"
        clean_env["PYTHONUNBUFFERED"] = "1"

        try:
            proc = subprocess.Popen(
                cmd,
                cwd=cwd,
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
        except Exception as exc:
            raise AdapterError(f"Failed to start CLI process '{self.cli_type}': {exc}") from exc

        output_lines: List[str] = []
        out_queue: queue.Queue = queue.Queue()
        done_flag = threading.Event()

        def _reader():
            try:
                for line in iter(proc.stdout.readline, ""):
                    out_queue.put(line)
                proc.stdout.close()
            finally:
                done_flag.set()

        t = threading.Thread(target=_reader, daemon=True)
        t.start()

        start_time = time.time()
        last_heartbeat = start_time

        while not done_flag.is_set() or not out_queue.empty():
            try:
                line = out_queue.get(timeout=0.5)
                stripped = line.rstrip("\r\n")
                if stripped and not is_mcp_or_noise_line(stripped):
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
                log_fn(f"⏱ Timeout expired after {elapsed:.1f}s, passing the baton.")
                self.last_status = "timeout"  # New status tracking
                return "\n".join(output_lines)  # No stub - just partial output

            if (now - last_heartbeat) >= 3.0 and not done_flag.is_set():
                log_fn(f"⏳ [{self.cli_type.upper()}] Thinking / Analyzing workspace (elapsed: {elapsed:.1f}s, PID: {proc.pid})...")
                last_heartbeat = now

        try:
            proc.wait(timeout=5.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            self.last_status = "timeout"  # New status tracking

        try:
            self.last_exit_code = getattr(proc, 'returncode', self.last_exit_code)
            _err = getattr(proc, 'stderr', None)
            if _err is not None and hasattr(_err, 'read'):
                try:
                    _raw_err = _err.read()
                    if isinstance(_raw_err, bytes):
                        _raw_err = _raw_err.decode('utf-8', errors='replace')
                    if _raw_err:
                        self.last_stderr = re.sub(r'(sk-[A-Za-z0-9_-]{6,}|AIza[A-Za-z0-9_-]{6,}|Bearer\s+[A-Za-z0-9._-]+)', '[REDACTED]', _raw_err)
                except Exception:
                    pass
        except Exception:
            pass
            
        self.last_status = "success"  # Mark as successful completion
        return "\n".join(output_lines)

    def _execute_command(
        self,
        cmd: List[str],
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        effective_cb = stream_cb or self.stream_cb
        effective_cwd = project_dir or os.getcwd()

        self.last_command = list(cmd)
        self.last_exit_code = None
        self.last_stderr = ""
        self.last_status = "success"  # Reset status before execution
        def _log(msg: str):
            if effective_cb:
                timestamp = datetime.now().strftime("%H:%M:%S")
                effective_cb(f"[{timestamp}] {msg}")

        _log(f"🚀 Launching {self.cli_type.upper()} CLI in: {effective_cwd}")
        _log(f"📋 Command: {' '.join(cmd[:3])} ... (timeout: {self.timeout_seconds}s)")

        if HAS_WINPTY and sys.platform == "win32":
            return self._execute_with_pty(cmd, effective_cwd, effective_cb, _log)
        else:
            return self._execute_with_subprocess(cmd, effective_cwd, effective_cb, _log)

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        raise NotImplementedError