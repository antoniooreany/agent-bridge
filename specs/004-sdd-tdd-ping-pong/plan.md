# Plan

1. Lock turn contract in contracts/turn.schema.json.
2. Write failing contract, loop-detection, and retry tests (TDD red).
3. Wire bridge_loop.py to schema validation & stop guards (TDD green).
4. Enforce CI checks on PRs to develop/main.
