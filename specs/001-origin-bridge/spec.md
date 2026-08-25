# Specification: Origin Bridge

Version: 1.0.0
Status: Approved
Complies with: CONSTITUTION.md v1.0.0

## 1. Problem
A developer is conversing between two tools: Antigravity CLI (interactive developer terminal agent) and Perplexity Pro (web chat / API). Manually copying and pasting answers back and forth in a loop is tedious and repetitive.

## 2. Goal
Automate bi-directional message forwarding between Antigravity and Perplexity in a loop until an explicit stop condition is met, without user manual intervention.

## 3. Scope
3.1. In Scope: Two-party text exchange, automatic message forwarding, stop-word detection, max rounds ceiling, progress callbacks, and graceful error handling.
3.2. Out of Scope for v1: Multi-agent routing (>2 parties), UI modifications, message rewriting.

## 4. Functional Requirements

### Requirement 1: Loop Initiation
- GIVEN an initial user prompt and designated starting party (Antigravity or Perplexity).
- WHEN the loop starts.
- THEN the initial prompt is dispatched to the starting party.

### Requirement 2: Message Forwarding
- GIVEN a received response from one party without the stop condition.
- WHEN received.
- THEN the exact verbatim text becomes the input for the opposing party; roles switch.

### Requirement 3: Stop Condition
- GIVEN a response containing the exact case-sensitive stop token `"ЗАВершено"` (first three letters uppercase, remaining lowercase).
- WHEN the token is detected in the response.
- THEN the loop terminates immediately and yields the final response.

### Requirement 4: Max Rounds Ceiling
- GIVEN no stop token is encountered after reaching `max_rounds` (default: 20).
- WHEN `max_rounds` is reached.
- THEN the loop halts gracefully, indicating that the round ceiling was reached, and returns the last message.

### Requirement 5: Execution Visibility
- GIVEN the loop is executing.
- WHEN a message is sent or received.
- THEN progress notifications (party, round index, text snippet) are emitted in real-time via a callback.

### Requirement 6: Error Resilience & Fast-Fail
- GIVEN an error occurs (timeout, network, auth, invalid shape).
- WHEN detected by an adapter.
- THEN an explicit `AdapterError` is raised with the failed side and reason, terminating the loop without silent retries.

## 5. Non-Functional Requirements
5.1. Secrets provided exclusively via `PERPLEXITY_API_KEY` environment variable.
5.2. Antigravity interactions isolated behind an adapter layer with shape validation.
5.3. Inter-round delay to avoid rate-limiting.
