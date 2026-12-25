# 004: SDD/TDD Ping-Pong Orchestrator

## Goal
Automate structured A<->B agent handoffs (CLI/API) with strict schemas, stop conditions, and zero manual copy-paste.

## Roles
- initiator: produces spec/diff/proposal
- reviewer: critiques, flags risks, outputs verdict (approved | changes_requested | blocked)

## Guardrails
- Max rounds & wall-clock timeout per turn
- Loop detection on identical artifact/verdict hashes
- Retry with backoff on 429/5xx
