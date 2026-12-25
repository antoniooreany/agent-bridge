# Spec 010: Persist Round JSONL Telemetry & Real CLI Exit/Stderr

## Status
Draft (TDD Red gate)

## Scenarios
- **CLI execution telemetry:**
  - GIVEN a CLI runner executing via `BaseCliRunner._execute_command`
  - WHEN a command finishes with success, non-zero exit code, or timeout
  - THEN `last_exit_code` and `last_stderr` hold the actual process return code and redacted stderr without breaking stdout or streaming callbacks.
- **Per-round JSONL persistence:**
  - GIVEN an active bridge loop in `src/agent_bridge/ui/server.py`
  - WHEN a turn ends (`_on_turn_end_cb` / `Round {event.round_idx} finished`)
  - THEN a session `PingPongJsonlLogger` is initialized/reused outside git-tracked source and `log_round(...)` appends one UTF-8 redacted JSONL record (`round_num`, `sender`, `receiver`, `prompt`, `received`, `duration_seconds`, `exit_code`, `stderr`, `command`).
- **Safe fallback:**
  - GIVEN no logger instance is attached when a turn ends
  - WHEN the turn-end callback runs
  - THEN no exception escapes to disrupt the bridge loop.
