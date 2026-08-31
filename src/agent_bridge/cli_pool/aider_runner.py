"""Aider AI Pair Programmer CLI Runner."""

import shutil
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner


def find_aider_bin() -> str:
    return shutil.which("aider") or shutil.which("aider.exe") or "aider"


class AiderRunner(BaseCliRunner):
    """Executes Aider CLI."""

    def __init__(self, timeout_seconds: float = 600.0, stream_cb: Optional[Callable[[str], None]] = None):
        super().__init__(cli_type="aider", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.bin_path = find_aider_bin()

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        cmd = [self.bin_path, "--model", "gpt-4o-mini", "--message", prompt, "--no-auto-commits", "--yes"]
        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
