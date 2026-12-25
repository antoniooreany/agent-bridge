# Spec 011: Logging Hardening

## Status
Planned

## Problem
Agent Bridge writes diagnostics through three disconnected channels: print calls, an in-memory UI queue, and a single shared JSONL file. CLI runs persist no telemetry. Error paths are silent. Secret redaction misses several token formats and does not cover UI telemetry or raw PTY output.

## Scenarios

### Unified structured logging
- GIVEN any Agent Bridge entry point
- WHEN it starts
- THEN it configures one logger namespace with JSON records, UTC timestamps, a run id, a stderr handler, and a rotating file handler under `BRIDGE_LOG_DIR`.

### Central secret redaction
- GIVEN text or a command that contains a secret
- WHEN it is written to any log sink
- THEN the secret is replaced with `[REDACTED]`.
- Supported formats: OpenAI-style `sk-`, Gemini `AIza`, GitHub `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_`, `github_pat_`, xAI `xai-`, Perplexity `pplx-`, Groq `gsk_`, `Bearer` tokens, and `key=value` or `token: value` pairs.
- The same redaction applies to JSONL records, `extra` payloads, UI log events, UI stream chunks, UI chat events, and the PTY transcript.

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

### UI telemetry safety
- GIVEN the UI log queue
- WHEN more than the configured limit of events arrive
- THEN the oldest events are dropped and the event index stays consistent.
- The UI response does not send `Access-Control-Allow-Origin: *`.

### Failures are visible
- GIVEN a log write fails or an optional feature raises
- WHEN the failure is handled
- THEN a warning is logged with the reason and no exception escapes.

### Provider diagnostics
- GIVEN Gemini key rotation or retry
- WHEN the event happens
- THEN the message reaches the configured logger or stream callback.

### Invalid first turn in UI
- GIVEN `POST /api/run` with `first_turn` other than `cli`
- WHEN the run initializes
- THEN the request does not fail with `NameError`.
