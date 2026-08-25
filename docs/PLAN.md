# Plan: Origin Bridge

Version: 1.0.0
Complies with: CONSTITUTION.md v1.0.0, SPECIFICATION.md v1.0.0

## 1. Architectural Overview
Three decoupled layers:
```
               cli.py / bridge_loop.py (Orchestration)
                             |
              +--------------+--------------+
              |                             |
      antigravity_adapter            perplexity_client
              |                             |
     CLI / Headless / API             Perplexity API
```

## 2. Components and Contracts
2.1. `constants.py`: Holds default configuration constants avoiding magic numbers (e.g. `DEFAULT_STOP_WORD = "ЗАВершено"`, `DEFAULT_MAX_ROUNDS = 20`, `DEFAULT_ROUND_DELAY_SECONDS = 1.0`, `DEFAULT_MODEL = "sonar-pro"`).
2.2. `exceptions.py`: `BridgeError`, `AdapterError`, `ConfigError`.
2.3. `antigravity_adapter.py`: `AntigravityAdapter.send(message: str) -> str`.
2.4. `perplexity_client.py`: `PerplexityClient.send(message: str, api_key: str) -> str`.
2.5. `config.py`: `BridgeConfig.load_from_env() -> BridgeConfig`.
2.6. `bridge_loop.py`: `BridgeLoop.run(...) -> str`.
2.7. `cli.py`: Entry point CLI.

## 3. Gitflow Branches
- `main`
- `develop`
- `feature/antigravity-adapter` (TASK-1, TASK-2)
- `feature/perplexity-client` (TASK-3, TASK-4)
- `feature/config` (TASK-5)
- `feature/bridge-loop-core` (TASK-6, TASK-7, TASK-8, TASK-9, TASK-10)
- `feature/cli-entrypoint` (TASK-11, TASK-12)
