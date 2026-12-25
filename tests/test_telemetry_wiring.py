"""Tests for runner and loop telemetry propagation."""

import io
import sys
import types
from unittest.mock import patch

from agent_bridge.antigravity_adapter import AntigravityAdapter
from agent_bridge.bridge_loop import BridgeLoop, LoopEvent
from agent_bridge.cli_pool.base import BaseCliRunner


class _TelemetryAdapter:
    def __init__(self, response="done"):
        self._response = response
        self.last_exit_code = 3
        self.last_stderr = "rate limit hit"
        self.last_command = ["claude", "-p", "prompt", "--token", "ghp_SecretValue123456"]

    def send(self, message):
        return self._response


class _PlainAdapter:
    def send(self, message):
        return "plain"


def test_loop_event_has_telemetry_defaults():
    event = LoopEvent(
        round_idx=1,
        sender="a",
        receiver="b",
        sent_message="m",
        received_message="r",
        timestamp="t",
        duration_seconds=0.1,
    )
    assert event.exit_code is None
    assert event.stderr == ""
    assert event.command is None


def test_bridge_loop_propagates_adapter_telemetry():
    loop = BridgeLoop(
        antigravity_adapter=_TelemetryAdapter(),
        perplexity_adapter=_PlainAdapter(),
        max_rounds=1,
    )
    result = loop.run("start", first_turn="antigravity")
    event = result.events[0]
    assert event.exit_code == 3
    assert event.stderr == "rate limit hit"
    assert event.command == ["claude", "-p", "prompt", "--token", "ghp_SecretValue123456"]


def test_bridge_loop_leaves_telemetry_empty_for_plain_adapter():
    loop = BridgeLoop(
        antigravity_adapter=_PlainAdapter(),
        perplexity_adapter=_PlainAdapter(),
        max_rounds=1,
    )
    event = loop.run("start", first_turn="antigravity").events[0]
    assert event.exit_code is None
    assert event.stderr == ""
    assert event.command is None


def test_antigravity_adapter_exposes_bound_runner_telemetry():
    class _Runner:
        last_exit_code = 5
        last_stderr = "stderr line"
        last_command = ["tool", "arg"]

        def run(self, message, project_dir=None, stream_cb=None):
            return "answer"

    runner = _Runner()
    adapter = AntigravityAdapter(runner=runner.run)
    assert adapter.send("hello") == "answer"
    assert adapter.last_exit_code == 5
    assert adapter.last_stderr == "stderr line"
    assert adapter.last_command == ["tool", "arg"]


class _FakeProc:
    def __init__(self):
        self.returncode = 2
        self.pid = 4242
        self.stdout = io.StringIO("hello world\n")
        self.stderr = io.StringIO("warn sk-secret-token-123456\n")

    def wait(self, timeout=None):
        return self.returncode

    def kill(self):
        pass


class _DummyRunner(BaseCliRunner):
    def run(self, prompt, project_dir=None, stream_cb=None):
        return self._execute_command(["dummy", prompt], project_dir=project_dir, stream_cb=stream_cb)


def test_subprocess_captures_stderr_separately_and_redacts(tmp_path):
    runner = _DummyRunner(cli_type="dummy", timeout_seconds=10.0)
    seen = []
    with patch("agent_bridge.cli_pool.base.HAS_WINPTY", False), patch(
        "subprocess.Popen", return_value=_FakeProc()
    ):
        out = runner.run("hi", project_dir=str(tmp_path), stream_cb=seen.append)

    assert "hello world" in out
    assert runner.last_exit_code == 2
    assert "warn" in runner.last_stderr
    assert "sk-secret-token-123456" not in runner.last_stderr
    assert runner.last_command == ["dummy", "hi"]
    assert any("hello world" in line for line in seen)
    assert any("[stderr]" in line and "sk-secret-token-123456" not in line for line in seen)


class _FakePty:
    def __init__(self):
        self.exitstatus = 0
        self._reads = 0
        self.terminated = False

    def isalive(self):
        return self._reads < 1

    def read(self, size):
        self._reads += 1
        return "pty output sk-secret-token-123456\n"

    def terminate(self, force=False):
        self.terminated = True


def test_pty_sets_exit_code_and_writes_redacted_transcript_outside_project(tmp_path, monkeypatch):
    log_dir = tmp_path / "logs"
    project_dir = tmp_path / "project"
    project_dir.mkdir()
    monkeypatch.setenv("BRIDGE_LOG_DIR", str(log_dir))

    fake_pty = _FakePty()
    fake_winpty = types.SimpleNamespace(
        PtyProcess=types.SimpleNamespace(spawn=lambda *args, **kwargs: fake_pty)
    )
    runner = _DummyRunner(cli_type="dummy", timeout_seconds=10.0)

    with patch.dict(sys.modules, {"winpty": fake_winpty}):
        out = runner._execute_with_pty(["dummy"], str(project_dir), None, lambda _msg: None)

    assert runner.last_exit_code == 0
    assert "pty output" in out
    assert not (project_dir / "agent_bridge_pty.log").exists()
    transcript = log_dir / "pty_transcript.log"
    assert transcript.exists()
    raw = transcript.read_text(encoding="utf-8")
    assert "pty output" in raw
    assert "sk-secret-token-123456" not in raw
    assert "[REDACTED]" in raw
