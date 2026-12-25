# Spec 010: Persist Round JSONL Telemetry & Real CLI Exit/Stderr

## Status
Implemented (TDD Red/Green verified)

## Scenarios
- **CLI execution telemetry:**
  - GIVEN a CLI runner executing via `BaseCliRunner._execute_command`
  - WHEN a command finishes with success, non-zero exit code, or fallback subprocess execution
  - THEN `last_exit_code` and `last_stderr` hold the process return code and redacted stderr without breaking stdout or streaming callbacks.
- **Per-round JSONL persistence:**
  - GIVEN an active bridge loop in `src/agent_bridge/ui/server.py`
  - WHEN a round finishes
  - THEN `persist_round_jsonl` initializes/reuses `PingPongJsonlLogger` outside git-tracked source and appends a redacted JSONL record.
- **Safe fallback:**
  - GIVEN no logger instance is attached
  - WHEN `persist_round_jsonl` runs
  - THEN no exception escapes to disrupt the bridge loop.
