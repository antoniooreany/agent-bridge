# Plan: Agent Bridge

Version: 1.1.0
Feature: 001-agent-bridge
Complies with: .specify/memory/constitution.md, specs/001-agent-bridge/spec.md

## 1. Architectural Overview
```
                     CLI / Minimal UI
                            │
                        BridgeLoop
                            │
               ProviderClient.send(text) → str
                            │
             ┌──────┬───────┴──────┬────────┐
            Mock  OpenAI         Gemini   Ollama
                    │              │        │
                    └──────┬───────┴────────┘
                           │
               OpenAICompatibleTransport
```

## 2. Components
1. `constants.py`: Holds `DEFAULT_STOP_WORD = "[[BRIDGE_DONE]]"`, `DEFAULT_MAX_ROUNDS = 6`, endpoints, and status codes.
2. `exceptions.py`: `BridgeError`, `AdapterError`, `ProviderError`, `ConfigError`.
3. `antigravity_adapter.py`: Antigravity CLI adapter with shape validation.
4. `providers/`:
   - `base.py`: `ProviderClientProtocol`.
   - `mock_client.py`: `MockClient` (zero-network deterministic replies).
   - `openai_compatible_transport.py`: Reusable transport for OpenAI, Gemini, and Ollama.
   - `openai_client.py`: OpenAI implementation.
   - `gemini_client.py`: Gemini implementation with multi-key rotation on 429.
   - `ollama_client.py`: Ollama implementation with health check and connection diagnostic.
   - `factory.py`: `ProviderFactory` with startup validation.
5. `bridge_loop.py`: Core orchestrator with `[[BRIDGE_DONE]]` last-line matching, max rounds (default 6), and progress callbacks.
6. `cli.py`: Command line entrypoint with `--provider (mock|openai|gemini|ollama)`, `--model`, `--prompt`, `--max-rounds`.
7. `ui/`: Minimal local web dashboard / TUI without secrets in browser.

## 3. Gitflow Delivery Waves
- **Wave 1: Zero-Cost Core & Contract**
  - `feature/provider-contract`
  - `feature/mock-provider`
  - `feature/bridge-loop-core`
  - `feature/cli-entrypoint`
- **Wave 2: Real Available Providers**
  - `feature/openai-compatible-transport`
  - `feature/openai-provider`
  - `feature/gemini-provider`
  - `feature/ollama-provider`
- **Wave 3: Interface**
  - `feature/local-ui`
