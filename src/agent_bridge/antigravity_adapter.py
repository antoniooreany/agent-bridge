"""Antigravity CLI Adapter with Live Process Streaming and Project Context."""

import inspect
import os
import shutil
import subprocess
import threading
import time
from typing import Any, Callable, Optional
from agent_bridge.exceptions import AdapterError
from agent_bridge.constants import DEFAULT_CLI_TIMEOUT_SECONDS
from agent_bridge.logging_setup import get_logger

_LOG = get_logger("antigravity_adapter")


def _normalize_pty_env(env):
    if env is None:
        return None
    return {str(k): str(v) for k, v in dict(env).items() if v is not None}

def _encode_winpty_env_block(env):
    norm = _normalize_pty_env(env)
    if not norm:
        return None
    sep = chr(0)
    return sep.join(f"{k}={v}" for k, v in norm.items()) + sep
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
    cmd = ["--print",
        message,
        "--dangerously-skip-permissions",
        "--disable-slash-commands",
        "--effort", "low",
        "--output-format", "text",
    ]

    if project_dir and os.path.isdir(project_dir):
        cmd.extend(["--add-dir", project_dir])

    clean_env = dict(os.environ)
    clean_env["CI"] = "1"
    clean_env["NO_COLOR"] = "1"
    # Do not set TERM=dumb, as we want to emulate a real terminal

    stdout_lines = []
    
    # Store process reference for timeout detection
    proc = None
    try:
        if os.name == "nt":
            import winpty
            
            # Use pywinpty on Windows
            pty = winpty.PTY(120, 30)
            # winpty requires the executable as a string, and args in a string or list
            import subprocess
            cmd_str = subprocess.list2cmdline(cmd)
            if cmd and os.path.normcase(str(cmd[0])).endswith(('agy', 'agy.exe')):
                cmd_str = subprocess.list2cmdline(cmd[1:])
            pty.spawn(agy_path, cmd_str, env=_encode_winpty_env_block(clean_env), cwd=target_cwd)
            
            def read_output():
                while True:
                    try:
                        data = pty.read(1024)
                        if not data:
                            break
                        # Handle basic ansi stripping or just pass it
                        stdout_lines.append(data)
                        if stream_cb:
                            stream_cb(data.strip())
                    except Exception:
                        break
            
            t_out = threading.Thread(target=read_output, daemon=True)
            t_out.start()
            
            start_time = time.time()
            timeout = DEFAULT_CLI_TIMEOUT_SECONDS
            
            while pty.isalive():
                if time.time() - start_time > timeout:
                    if hasattr(pty, "close"): pty.close()
                    full_stdout = "".join(stdout_lines).strip()
                    return full_stdout  # Return partial output without stub
                time.sleep(0.2)
                
            t_out.join(timeout=2)
            if hasattr(pty, "close"): pty.close()
            
            full_stdout = "".join(stdout_lines).strip()
            return full_stdout or "Empty response received from Antigravity CLI."
            
        else:
            # POSIX systems (Linux/Mac)
            import pty
            import select
            
            master_fd, slave_fd = pty.openpty()
            
            proc = subprocess.Popen(
                cmd,
                cwd=target_cwd,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=clean_env,
            )
            
            os.close(slave_fd)
            
            def read_pty():
                while True:
                    r, _, _ = select.select([master_fd], [], [], 0.1)
                    if r:
                        try:
                            data = os.read(master_fd, 1024).decode("utf-8", "replace")
                            if not data:
                                break
                            stdout_lines.append(data)
                            if stream_cb and data.strip():
                                stream_cb(data.strip())
                        except OSError:
                            break
                    if proc.poll() is not None:
                        # read any remaining data
                        try:
                            data = os.read(master_fd, 1024).decode("utf-8", "replace")
                            if data:
                                stdout_lines.append(data)
                                if stream_cb and data.strip():
                                    stream_cb(data.strip())
                        except OSError as exc:
                            _LOG.debug("PTY drain read stopped: %s", exc)
                        break
            
            t_out = threading.Thread(target=read_pty, daemon=True)
            t_out.start()
            
            start_time = time.time()
            timeout = DEFAULT_CLI_TIMEOUT_SECONDS
            while proc.poll() is None:
                if time.time() - start_time > timeout:
                    proc.kill()
                    full_stdout = "".join(stdout_lines).strip()
                    return full_stdout  # Return partial output without stub
                time.sleep(0.2)
                
            t_out.join(timeout=2)
            os.close(master_fd)
            
            full_stdout = "".join(stdout_lines).strip()
            
            if proc.returncode != 0 and not full_stdout:
                raise AdapterError(f"Antigravity CLI exited with code {proc.returncode}")
                
            return full_stdout or "Empty response received from Antigravity CLI."
            
    except subprocess.TimeoutExpired as exc:
        raise AdapterError(f"Antigravity CLI execution timed out in {target_cwd}: {exc}") from exc
    except Exception as exc:
        raise AdapterError(f"Failed to spawn Antigravity CLI process: {exc}") from exc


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
        telemetry_source: Optional[Any] = None,
    ):
        self._runner = runner or _default_runner
        self._project_dir = project_dir
        self._stream_cb = stream_cb
        self._telemetry_source = (
            telemetry_source if telemetry_source is not None else getattr(runner, "__self__", None)
        )

    @property
    def project_dir(self) -> Optional[str]:
        return self._project_dir

    @property
    def last_exit_code(self) -> Optional[int]:
        return getattr(self._telemetry_source, "last_exit_code", None)

    @property
    def last_stderr(self) -> str:
        return getattr(self._telemetry_source, "last_stderr", "") or ""

    @property
    def last_command(self) -> Optional[list]:
        return getattr(self._telemetry_source, "last_command", None)

    @property
    def last_status(self) -> str:
        """Returns the execution status: 'success', 'timeout', or 'error' (if exception occurred)."""
        try:
            return getattr(self._telemetry_source, "last_status", "success")
        except Exception:
            return "error"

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