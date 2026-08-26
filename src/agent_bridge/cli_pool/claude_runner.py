"""Claude Code CLI Runner."""

import shutil
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner


def find_claude_bin() -> str:
    return shutil.which("claude") or shutil.which("claude.cmd") or shutil.which("claude.exe") or "claude"


class ClaudeRunner(BaseCliRunner):
    """Executes Anthropic Claude Code CLI."""

    def __init__(self, timeout_seconds: float = 600.0, stream_cb: Optional[Callable[[str], None]] = None):
        super().__init__(cli_type="claude-code", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.bin_path = find_claude_bin()

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        cmd = [self.bin_path, "-p", prompt, "--dangerously-skip-permissions"]
        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
