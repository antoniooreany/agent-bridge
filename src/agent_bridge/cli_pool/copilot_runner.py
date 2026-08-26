"""GitHub Copilot CLI Runner."""

import shutil
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner


def find_copilot_bin() -> str:
    return shutil.which("gh") or shutil.which("copilot") or "gh"


class CopilotRunner(BaseCliRunner):
    """Executes GitHub Copilot in the CLI."""

    def __init__(self, timeout_seconds: float = 600.0, stream_cb: Optional[Callable[[str], None]] = None):
        super().__init__(cli_type="copilot", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.bin_path = find_copilot_bin()

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        if "gh" in self.bin_path:
            cmd = [self.bin_path, "copilot", "suggest", "-t", "shell", prompt]
        else:
            cmd = [self.bin_path, "suggest", prompt]
        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
