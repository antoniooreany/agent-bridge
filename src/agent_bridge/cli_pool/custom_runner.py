"""Custom Command CLI Runner."""

import shlex
from typing import Callable, Optional
from agent_bridge.cli_pool.base import BaseCliRunner
from agent_bridge.exceptions import AdapterError


class CustomRunner(BaseCliRunner):
    """Executes arbitrary CLI template commands."""

    def __init__(
        self,
        command_template: str,
        timeout_seconds: float = 600.0,
        stream_cb: Optional[Callable[[str], None]] = None,
    ):
        super().__init__(cli_type="custom", timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        self.command_template = command_template

    def run(
        self,
        prompt: str,
        project_dir: Optional[str] = None,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> str:
        if not self.command_template:
            raise AdapterError("Custom CLI command template cannot be empty.")

        ctx_dir = project_dir or ""
        cmd_str = self.command_template.replace("{prompt}", prompt).replace("{project_dir}", ctx_dir)
        cmd = shlex.split(cmd_str, posix=False)

        return self._execute_command(cmd, project_dir=project_dir, stream_cb=stream_cb)
