"""TDD tests for BaseCliRunner stderr/exit_code attributes and server logger wiring."""

from agent_bridge.cli_pool.base import BaseCliRunner
from agent_bridge.ui import server


def test_base_cli_runner_exposes_stderr_and_exit_code_fields():
    runner = BaseCliRunner(cli_type="opencode", timeout_seconds=10.0)
    assert hasattr(runner, "last_exit_code")
    assert hasattr(runner, "last_stderr")


def test_server_imports_pingpong_jsonl_logger():
    assert hasattr(server, "PingPongJsonlLogger")
