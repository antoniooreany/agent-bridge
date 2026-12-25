# Spec 005: Default CLI Timeout 60s

- GIVEN default environment configuration without `BRIDGE_CLI_TIMEOUT_SECONDS`
- WHEN `BridgeConfig.load_from_env()` or Web UI defaults are initialized
- THEN `DEFAULT_CLI_TIMEOUT_SECONDS` is `60.0` and UI timeout controls default to `60` seconds.
