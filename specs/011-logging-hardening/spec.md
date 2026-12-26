# Spec 011: Logging Hardening

## Status
In progress

## Problem
Agent Bridge writes diagnostics through three disconnected channels: print calls, an in-memory UI queue, and a single shared JSONL file. CLI runs persist no telemetry. Error paths are silent. Secret redaction misses several token formats and does not cover UI telemetry or raw PTY output. Log files grow without limit and a damaged JSONL file blocks appends.

## Scenarios

### Unified structured logging
- GIVEN any Agent Bridge entry point
- WHEN it starts
- THEN it configures one logger namespace with JSON records, UTC timestamps, a run id, a stderr handler, and a rotating file handler under `BRIDGE_LOG_DIR`.
- `BRIDGE_LOG_LEVEL` sets the stderr level. The default is `WARNING`. The file handler always records `INFO` and above.

### Central secret redaction
- GIVEN text, a command, or a nested payload that contains a secret
- WHEN it is written to any log sink
- THEN the secret is replaced with `[REDACTED]`.
- Supported formats: OpenAI-style `sk-`, Gemini `AIza`, GitHub `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`, xAI `xai-`, Perplexity `pplx-`, Groq `gsk_`, `Bearer` tokens, and `key=value` or `token: value` pairs.
- The same redaction applies to JSONL records, `extra` payloads, UI log events, UI stream chunks, UI chat events, the PTY transcript, and structured log messages.

### Content capture policy
- GIVEN `BRIDGE_LOG_PROMPT_CONTENT` is `off`, `redacted`, or `full`
- WHEN a JSONL round record is written
- THEN:
  - `off` stores empty `prompt`, `received`, and `stderr` fields. `char_count` and `duration_seconds` stay present.
  - `redacted` (default) stores redacted text.
  - `full` stores raw `prompt` and `received`. `stderr` and `command` stay redacted.
- An invalid value falls back to `redacted`.

### Log retention
- GIVEN log files older than `BRIDGE_LOG_RETENTION_DAYS` (default 7) in the log directory
- WHEN logging is configured or a session logger is created
- THEN expired `*.jsonl` and `*.log` files are removed.
- Files of other types and newer files are kept.
- Cleanup failures are logged and do not stop the application.

### Corrupt JSONL recovery
- GIVEN an existing JSONL session file with an invalid line
- WHEN a logger opens that file
- THEN the damaged file is renamed to `<name>.corrupt-<timestamp>.bak`.
- THEN the logger starts a fresh file and logs a warning.

### End-to-end round telemetry
- GIVEN a round executed through a CLI runner
- WHEN the round finishes
- THEN the loop event carries `exit_code`, `stderr`, and `command` from the runner.
- THEN the JSONL round record contains the real values, not empty defaults.
- The subprocess fallback captures stderr separately and keeps stdout streaming.
- The PTY path records its exit code and does not write a raw transcript into the target project directory.

### Per-run JSONL session files
- GIVEN a CLI run or a UI run
- WHEN it starts
- THEN a new file `<log_dir>/<run_id>.jsonl` is created with a `session_start` record.
- WHEN the run ends
- THEN a `session_end` record is appended with the outcome.
- CLI runs write round records and session records too.

### Throttled repeated logs
- GIVEN a repeated diagnostic with a throttle interval
- WHEN it is logged more often than the interval
- THEN only the first call per interval is emitted.
- Heartbeat logs from CLI runners use this throttle.

### UI telemetry safety
- GIVEN the UI log queue
- WHEN more than the configured limit of events arrive
- THEN the oldest events are dropped and the event index stays consistent.
- The UI response does not send `Access-Control-Allow-Origin: *`.

### Failures are visible
- GIVEN a log write fails or an optional feature raises
- WHEN the failure is handled
- THEN a warning is logged with the reason and no exception escapes.
- A failed JSONL round write is surfaced in the UI telemetry as an `ERROR` log line.

### Provider diagnostics
- GIVEN Gemini key rotation or retry
- WHEN the event happens
- THEN the message reaches the configured logger or stream callback.

### Invalid first turn in UI
- GIVEN `POST /api/run` with `first_turn` other than `cli`
- WHEN the run initializes
- THEN the request does not fail with `NameError`.
