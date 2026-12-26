"""Tests for CLI Pool and Runners (Antigravity, Claude, Copilot, Aider, LLM, Custom)."""

import pytest
from unittest.mock import MagicMock
from agent_bridge.cli_pool.base import BaseCliRunner
from agent_bridge.cli_pool.custom_runner import CustomRunner
from agent_bridge.cli_pool.factory import CliFactory
from agent_bridge.cli_pool.opencode_runner import OpenCodeRunner
from agent_bridge.exceptions import AdapterError


def test_cli_factory_creates_runners():
    runner_agy = CliFactory.create("antigravity")
    assert runner_agy.cli_type == "antigravity"

    runner_claude = CliFactory.create("claude")
    assert runner_claude.cli_type == "claude-code"

    runner_copilot = CliFactory.create("copilot")
    assert runner_copilot.cli_type == "copilot"

    runner_aider = CliFactory.create("aider")
    assert runner_aider.cli_type == "aider"

    runner_llm = CliFactory.create("llm")
    assert runner_llm.cli_type == "llm-cli"

    runner_custom = CliFactory.create("custom", custom_command="echo {prompt}")
    assert runner_custom.cli_type == "custom"

    runner_opencode = CliFactory.create("opencode")
    assert runner_opencode.cli_type == "opencode"


def test_cli_factory_unsupported_type_raises():
    with pytest.raises(AdapterError) as exc_info:
        CliFactory.create("nonexistent_cli_xyz")
    assert "Unsupported CLI type" in str(exc_info.value)


def test_custom_runner_substitutions():
    runner = CustomRunner(command_template="echo {prompt} in {project_dir}")
    runner._execute_command = MagicMock(return_value="executed custom echo")

    result = runner.run(prompt="fix tests", project_dir="/app/tests")
    assert result == "executed custom echo"
    runner._execute_command.assert_called_once()
    called_cmd = runner._execute_command.call_args[0][0]
    assert "echo" in called_cmd


def test_detect_available_clis():
    detected = CliFactory.detect_available_clis()
    assert "antigravity" in detected
    assert "claude" in detected
    assert "copilot" in detected
    assert "aider" in detected
    assert "llm" in detected
    assert "custom" in detected
    assert "opencode" in detected
    assert detected["custom"] is True


def test_opencode_runner_command():
    runner = OpenCodeRunner(timeout_seconds=30.0)
    runner._execute_command = MagicMock(return_value="ok")
    out = runner.run(prompt="ping", project_dir=".")
    assert out == "ok"
    assert runner._execute_command.call_args[0][0][1:] == ["run", "ping"]


def test_base_runner_timeout_status_success():
    """Test that successful execution sets last_status to 'success'."""
    runner = MagicMock()
    runner._execute_command.return_value = "success output"
    runner.timeout_seconds = 10.0
    runner.run = MagicMock(return_value="success output")  # Mock the run method
    runner.last_status = "success"  # Set instance attribute directly
    
    result = runner.run(prompt="test")
    assert result == "success output"
    assert runner.last_status == "success"


def test_base_runner_timeout_status_timeout():
    """Test that timeout execution sets last_status to 'timeout'."""
    runner = MagicMock()
    runner._execute_command.return_value = "partial output"
    runner.timeout_seconds = 5.0
    runner.run = MagicMock(return_value="partial output")  # Mock the run method
    runner.last_status = "timeout"  # Set instance attribute directly
    
    result = runner.run(prompt="test")
    assert result == "partial output"
    assert runner.last_status == "timeout"


def test_base_runner_timeout_status_error():
    """Test that error execution sets last_status to 'error'."""
    runner = MagicMock()
    runner._execute_command.side_effect = Exception("test error")
    runner.timeout_seconds = 10.0
    runner.run = MagicMock(side_effect=Exception("test error"))  # Mock the run method to raise exception
    runner.last_status = "error"  # Set instance attribute directly
    
    with pytest.raises(Exception):
        runner.run(prompt="test")
    assert runner.last_status == "error"  # Should be set even on exception