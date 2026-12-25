# Plan: Logging Hardening

## Components
1. `redaction.py`: one source of truth for text, command, and nested payload redaction.
2. `logging_setup.py`: logger configuration, JSON formatter, run id context, log directory and level resolution, retention cleanup, log throttling.
3. `jsonl_logger.py`: uses `redaction.py`, adds `log_event` for session records, file write lock, content capture policy, corrupt file recovery, shared `persist_round_event`.
4. `constants.py`: log level, log file, rotation, retention, content policy, queue limit, and PTY transcript names.
5. `cli_pool/base.py`: captures `last_command`, `last_exit_code`, and `last_stderr` in both PTY and subprocess paths. Writes a redacted PTY transcript to the log directory. Uses throttled heartbeat logs.
6. `antigravity_adapter.py`: exposes runner telemetry through `last_exit_code`, `last_stderr`, and `last_command`.
7. `bridge_loop.py`: `LoopEvent` carries telemetry, uses `perf_counter`, logs round lifecycle.
8. `providers/factory.py` and `gemini_client.py`: factory passes an optional log callback.
9. `ui/server.py`: bounded redacted event queue, per-run JSONL logger, session start and end records, no wildcard CORS, fixed `provider_display` initialization, visible JSONL write failures.
10. `cli.py`: logging setup, per-run JSONL logger, session records, round persistence.

## Delivery
1. Spec and plan on `feature/logging-hardening`.
2. Red tests for redaction, telemetry wiring, logging setup, retention, corrupt JSONL recovery, throttling, content policy, and UI safety.
3. Green implementation.
4. Refactor and full local CI gate.
5. Pull request into `develop`, wait for CI, merge.

## Verification
- `python -m pytest -q --tb=short`
- JSON schema check from `.github/workflows/ci.yml`
