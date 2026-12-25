# Spec 007: Detailed Per-Round JSONL Ping-Pong Logging

- GIVEN an active ping-pong session between CLI worker and AI reviewer
- WHEN each round executes (including CLI invocation, exit code, and stderr)
- THEN append one valid UTF-8 JSONL record per round with timestamp, session_id, round, sender, receiver, prompt, received, duration_seconds, char_count, exit_code, and stderr (with basic secret redaction).
