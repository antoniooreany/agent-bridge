# Plan: Multi-Provider Support & Web Dashboard

Version: 1.0.0
Feature: 002-multi-provider-and-ui
Complies with: .specify/memory/constitution.md, specs/002-multi-provider-and-ui/spec.md

## 1. Architecture Overview
```
                          Web UI / CLI
                               |
                           BridgeLoop
                               |
              +----------------+----------------+
              |                                 |
      AntigravityAdapter                 ProviderFactory
                                                |
               +----------+----------+----------+----------+----------+
               |          |          |          |          |          |
             Mock       OpenAI    Gemini     Ollama     Claude    Perplexity
                                 (Multi-Key)
```

## 2. Components
1. `agent_bridge/constants.py`: Provider names, default endpoints, default models, server ports, HTTP status codes.
2. `agent_bridge/providers/`:
   - `base.py`: `BaseProviderClient` protocol/abstract class.
   - `mock_client.py`: `MockClient`.
   - `openai_client.py`: `OpenAIClient`.
   - `gemini_client.py`: `GeminiClient` with `KeyRing` rotation for multiple Google AI accounts.
   - `ollama_client.py`: `OllamaClient`.
   - `claude_client.py`: `ClaudeClient`.
   - `perplexity_client.py`: `PerplexityClient`.
   - `factory.py`: `create_provider_client(provider_name, config)`.
3. `agent_bridge/ui/`:
   - `server.py`: Lightweight HTTP server with REST endpoints (`/api/status`, `/api/run`, `/api/stop`, `/api/events`).
   - `static/index.html`: Web interface with real-time UI.
4. `agent_bridge/cli.py`: Integrated `--provider`, `--gemini-keys`, `--ui` options.
