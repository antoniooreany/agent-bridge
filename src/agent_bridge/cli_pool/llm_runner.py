"""LLM CLI / Simon Willison LLM Runner."""

import shutil
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner


def find_llm_bin() -> str:
    return shutil.which("llm") or shutil.which("llm.exe") or "llm"


class LlmRunner(BaseCliRunner):
    """Executes LLM CLI."""

    def __init__(self, timeout_seconds: float = 600.0, stream_cb: Optional[Callable[[str], None]] = None):
        super().__init__(cli_type="llm-cli", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.bin_path = find_llm_bin()

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        cmd = [self.bin_path, "prompt", prompt]
        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
