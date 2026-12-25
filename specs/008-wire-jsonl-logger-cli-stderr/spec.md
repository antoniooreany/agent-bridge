# Spec 008: Wire PingPongJsonlLogger & CLI stderr/exit_code Capture

- GIVEN `BaseCliRunner` and `server.py`
- WHEN a CLI command finishes or a ping-pong round emits telemetry
- THEN `last_exit_code` and `last_stderr` are captured on `BaseCliRunner` and `PingPongJsonlLogger` is wired into `server.py` (when hook markers are present).
