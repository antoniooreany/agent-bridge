# Specification: Agent Bridge

Version: 1.1.0
Feature: 001-agent-bridge
Status: Approved
Complies with: .specify/memory/constitution.md

## 1. Problem
A developer is conversing between two tools: Antigravity CLI (interactive developer terminal agent) and an external AI Provider (OpenAI ChatGPT, Google Gemini, local Ollama, or an offline Mock simulator). Manually copying and pasting answers back and forth in a loop is tedious and repetitive.

## 2. Goal
Automate bi-directional message forwarding between Antigravity CLI and a configurable second AI provider in a bounded loop until an explicit stop condition is met, without user manual intervention.

## 3. Scope (Version 1.0)
3.1. Supported Providers in v1:
  - `mock`: Scripted / deterministic responses without network or API keys.
  - `openai`: ChatGPT using `OPENAI_API_KEY`.
  - `gemini`: Google AI Studio using `GEMINI_API_KEY` (or multi-key rotation via `GEMINI_API_KEYS`).
  - `ollama`: Local offline daemon (`http://localhost:11434`), zero keys.
3.2. Out of Scope for Initial v1:
  - Perplexity API and Claude API are deferred to separate future extension specs pending confirmed budgets and keys.
3.3. Core Architecture:
  - Universal `OpenAICompatibleTransport` shared across OpenAI, Gemini (`https://generativelanguage.googleapis.com/v1beta/openai`), and Ollama (`http://localhost:11434/v1`).

## 4. Functional Requirements

### Requirement 1: Loop Initiation
- GIVEN an initial user prompt and designated starting party (`antigravity` or `ai`).
- WHEN the loop starts.
- THEN the initial prompt is dispatched to the designated starting party.

### Requirement 2: Verbatim Forwarding
- GIVEN a received response from one party without the stop marker.
- WHEN received.
- THEN the verbatim text becomes the input for the opposing party; roles alternate.

### Requirement 3: Robust Stop Condition (`[[BRIDGE_DONE]]`)
- GIVEN a response ending with the stop token `[[BRIDGE_DONE]]` on the last non-empty line.
- WHEN detected.
- THEN the loop halts immediately, strips or presents the final answer, and reports successful termination.

### Requirement 4: Bounded Rounds Limit
- GIVEN no stop token is encountered.
- WHEN total rounds reach `max_rounds` (default: 6).
- THEN the loop halts gracefully, indicating that the round ceiling was reached, returning the last message.

### Requirement 5: Execution Visibility Callback
- GIVEN the loop is executing.
- WHEN a message is dispatched or received.
- THEN a real-time progress callback emits event notifications (round index, active party, snippet).

### Requirement 6: Fast-Fail & Error Resilience
- GIVEN an adapter encounters an error (auth, timeout, connection, invalid shape).
- WHEN detected.
- THEN an explicit `ProviderError` / `AdapterError` is raised, terminating the loop without silent infinite retries.

### Requirement 7: Startup Configuration Validation
- GIVEN a selected provider at startup:
  - `mock`: Requires no secret.
  - `openai`: Requires `OPENAI_API_KEY`.
  - `gemini`: Requires `GEMINI_API_KEY` or `GEMINI_API_KEYS`.
  - `ollama`: Requires accessible local endpoint.
