# Specification: Multi-Provider Support & Web Dashboard

Version: 1.0.0
Feature: 002-multi-provider-and-ui
Status: Approved
Complies with: .specify/memory/constitution.md

## 1. Problem
Currently, Agent Bridge only implements Perplexity API integration directly. However, the user possesses OpenAI API access, 4 Google AI Studio (Gemini) accounts, and local Ollama models, as well as needing offline Mock simulation and Anthropic (Claude) capabilities. Additionally, running and monitoring iterative dialogue in terminal alone lacks visual oversight.

## 2. Goal
1. Support multi-provider AI backends:
   - `mock`: Instant zero-key dry-run test mode.
   - `openai`: ChatGPT (`gpt-4o`, `gpt-4o-mini`, `o3-mini`).
   - `gemini`: Google AI Studio with multi-key rotation across multiple accounts on quota/rate limits.
   - `ollama`: Free local offline models (`qwen2.5-coder`, `llama3.2`, `deepseek-r1`).
   - `claude`: Anthropic Messages API (`claude-3-7-sonnet`, `claude-3-5-haiku`).
   - `perplexity`: Perplexity API (`sonar-pro`, `sonar`).
2. Provide a lightweight, responsive Web UI dashboard (`--ui`) allowing users to select providers, configure keys/rotation, start/stop loops, and observe live bi-directional conversations.

## 3. Functional Requirements

### Requirement 1: Provider Selection & Factory
- GIVEN a specified provider name (`mock`, `openai`, `gemini`, `ollama`, `claude`, `perplexity`).
- WHEN initialized.
- THEN the system instantiates the corresponding provider client conforming to the standard `send(message: str) -> str` interface.

### Requirement 2: Mock Client Simulation
- GIVEN provider is set to `mock`.
- WHEN executing the loop.
- THEN responses are generated deterministically or progressively without external network calls, yielding the configured stop word at a specified round.

### Requirement 3: Google Gemini Multi-Key Rotation
- GIVEN multiple Gemini API keys provided (e.g. `GEMINI_API_KEYS` comma-separated).
- WHEN a key encounters HTTP 429 (ResourceExhausted / Rate Limit).
- THEN the client automatically rotates to the next available key and retries the request seamlessly.

### Requirement 4: Ollama Local Inference
- GIVEN provider is set to `ollama`.
- WHEN a prompt is dispatched.
- THEN the client communicates with the local Ollama daemon (`http://localhost:11434`), supporting custom model names without requiring API keys.

### Requirement 5: OpenAI & Claude Clients
- GIVEN `OPENAI_API_KEY` or `ANTHROPIC_API_KEY`.
- WHEN configured.
- THEN requests are dispatched to OpenAI `/v1/chat/completions` or Anthropic `/v1/messages` with structured schema validation and error reporting.

### Requirement 6: Web Dashboard Interface
- GIVEN `--ui` flag is passed to CLI or web server is started.
- WHEN accessed via browser (`http://127.0.0.1:8765`).
- THEN the UI displays:
  - Configuration panel (Provider selector, model, API keys, stop word, max rounds).
  - Live execution controls (Start / Stop).
  - Real-time conversation stream with distinct party indicators and round timestamps.
