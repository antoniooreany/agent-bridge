"""CLI Factory for detecting and instantiating CLI Runners."""

import os
import shutil
from typing import Callable, Dict, Optional
from agent_bridge.cli_pool.aider_runner import AiderRunner, find_aider_bin
from agent_bridge.cli_pool.antigravity_runner import AntigravityRunner, find_antigravity_bin
from agent_bridge.cli_pool.base import BaseCliRunner
from agent_bridge.cli_pool.claude_runner import ClaudeRunner, find_claude_bin
from agent_bridge.cli_pool.copilot_runner import CopilotRunner, find_copilot_bin
from agent_bridge.cli_pool.custom_runner import CustomRunner
from agent_bridge.cli_pool.llm_runner import LlmRunner, find_llm_bin
from agent_bridge.cli_pool.opencode_runner import OpenCodeRunner, find_opencode_bin
from agent_bridge.exceptions import AdapterError


class CliFactory:
    """Creates CLI Runner instances and scans available local binaries."""

    @staticmethod
    def detect_available_clis() -> Dict[str, bool]:
        """Detects whether each CLI tool is installed in the system PATH."""
        agy_path = find_antigravity_bin()
        claude_path = find_claude_bin()
        copilot_path = find_copilot_bin()
        aider_path = find_aider_bin()
        llm_path = find_llm_bin()
        opencode_path = find_opencode_bin()

        return {
            "antigravity": bool(os.path.exists(agy_path) or shutil.which("agy")),
            "claude": bool(shutil.which(claude_path) or os.path.exists(claude_path)),
            "copilot": bool(shutil.which(copilot_path) or os.path.exists(copilot_path)),
            "aider": bool(shutil.which(aider_path) or os.path.exists(aider_path)),
            "llm": bool(shutil.which(llm_path) or os.path.exists(llm_path)),
            "opencode": bool(shutil.which(opencode_path) or os.path.exists(opencode_path)),
            "custom": True,
        }

    @staticmethod
    def create(
        cli_type: str = "antigravity",
        custom_command: Optional[str] = None,
        timeout_seconds: float = 600.0,
        stream_cb: Optional[Callable[[str], None]] = None,
    ) -> BaseCliRunner:
        c_type = (cli_type or "antigravity").lower().strip()

        if c_type in ("antigravity", "agy"):
            return AntigravityRunner(timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        if c_type in ("claude", "claude-code"):
            return ClaudeRunner(timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        if c_type in ("copilot", "gh-copilot", "github-copilot"):
            return CopilotRunner(timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        if c_type == "aider":
            return AiderRunner(timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        if c_type in ("llm", "llm-cli", "openai-cli", "codex"):
            return LlmRunner(timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        if c_type in ("opencode", "open-code"):
            return OpenCodeRunner(timeout_seconds=timeout_seconds, stream_cb=stream_cb)
        if c_type == "custom":
            return CustomRunner(command_template=custom_command or "", timeout_seconds=timeout_seconds, stream_cb=stream_cb)

        raise AdapterError(f"Unsupported CLI type '{cli_type}'. Supported: antigravity, claude, copilot, aider, llm, opencode, custom")
