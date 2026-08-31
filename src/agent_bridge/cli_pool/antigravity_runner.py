"""Antigravity CLI Runner."""

import os
import shutil
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner
from agent_bridge.exceptions import AdapterError


def find_antigravity_bin() -> str:
    found = shutil.which("agy") or shutil.which("agy.exe")
    if found:
        return found
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    if local_app_data:
        fallback = os.path.join(local_app_data, "agy", "bin", "agy.exe")
        if os.path.exists(fallback):
            return fallback
    return "agy"


class AntigravityRunner(BaseCliRunner):
    """Executes Antigravity CLI (agy)."""

    def __init__(self, timeout_seconds: float = 1800.0, stream_cb: Optional[Callable[[str], None]] = None):
        super().__init__(cli_type="antigravity", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.bin_path = find_antigravity_bin()

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        cmd = [
            self.bin_path,
            "-p", prompt,
            "--dangerously-skip-permissions",
            "--disable-slash-commands",
            "--effort", "low",
            "--output-format", "text",
            "--print-timeout", "30m"
        ]
        if project_dir:
            cmd.extend(["--add-dir", project_dir])
        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
