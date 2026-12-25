import io
import json
from unittest.mock import patch

from agent_bridge.cli_pool.base import BaseCliRunner
import agent_bridge.ui.server as server_mod


class _DummyRunner(BaseCliRunner):
    def find_bin(self):
        return "dummy"

    def run(self, prompt, project_dir, stream_cb=None):
        return self._execute_command(["dummy", prompt], project_dir=str(project_dir), stream_cb=stream_cb)


class _FakeProc:
    def __init__(self):
        self.returncode = 2
        self.stdout = io.StringIO("hello\n")
        self.stderr = io.StringIO("sk-secret-token-123456\n")

    def poll(self):
        return self.returncode

    def wait(self, timeout=None):
        return self.returncode

    def terminate(self):
        pass

    def kill(self):
        pass


def test_execute_command_captures_nonzero_exit_and_stderr_preserving_stdout():
    runner = _DummyRunner(cli_type="dummy")
    seen = []

    with patch("agent_bridge.cli_pool.base.winpty", None, create=True), \
         patch("subprocess.Popen", return_value=_FakeProc()):
        out = runner.run("hi", ".", stream_cb=seen.append)

    assert "hello" in out
    assert runner.last_exit_code == 2
    assert "sk-secret-token-123456" not in (runner.last_stderr or "")


def test_persist_round_jsonl_appends_redacted_record(tmp_path, monkeypatch):
    log_dir = tmp_path / "logs"
    monkeypatch.setattr(server_mod, "_jsonl_logger", None, raising=False)
    monkeypatch.setattr(server_mod, "_JSONL_LOG_DIR", log_dir, raising=False)

    event = type(
        "LoopEvent",
        (),
        {
            "round_idx": 1,
            "sender": "claude",
            "receiver": "gemini",
            "sent_message": "Bearer secret-abc",
            "received_message": "ok",
            "timestamp": "2026-12-25T08:00:00Z",
            "duration_seconds": 1.25,
            "exit_code": 0,
            "stderr": "",
            "command": ["claude", "-p"],
        },
    )()

    server_mod.persist_round_jsonl(event, log_dir=log_dir)

    files = list(log_dir.glob("*.jsonl"))
    assert len(files) == 1
    record = json.loads(files[0].read_text(encoding="utf-8").splitlines()[-1])
    assert record["round"] == 1
    assert "secret-abc" not in json.dumps(record)


def test_persist_round_jsonl_safe_fallback_when_logger_uninitialized(tmp_path, monkeypatch):
    monkeypatch.setattr(server_mod, "_jsonl_logger", None, raising=False)
    event = type(
        "LoopEvent",
        (),
        {
            "round_idx": 2,
            "sender": "a",
            "receiver": "b",
            "sent_message": "p",
            "received_message": "r",
            "timestamp": "2026-12-25T08:01:00Z",
            "duration_seconds": 0.5,
        },
    )()
    server_mod.persist_round_jsonl(event, log_dir=tmp_path / "fallback_logs")
