# Spec 006: OpenCode CLI Worker

- GIVEN `CliFactory` and `workerCliSelect` UI controls
- WHEN `opencode` is requested as Side 1 CLI worker
- THEN `OpenCodeRunner` resolves `opencode` binary, reports `cli_type == "opencode"`, executes non-interactive prompt command, and is listed in `detect_available_clis()` and UI select.
