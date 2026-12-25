"""OpenCode CLI Runner."""

import shutil
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner


def find_opencode_bin() -> str:
    return shutil.which("opencode") or shutil.which("opencode.cmd") or shutil.which("opencode.exe") or "opencode"


class OpenCodeRunner(BaseCliRunner):
    """Executes OpenCode CLI in non-interactive mode."""

    def __init__(self, timeout_seconds: float = 600.0, stream_cb: Optional[Callable[[str], None]] = None):
        super().__init__(cli_type="opencode", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.bin_path = find_opencode_bin()

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        cmd = [self.bin_path, "run", prompt]
        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
