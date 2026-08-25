# Tasks: Agent Bridge

Version: 1.1.0
Feature: 001-agent-bridge

## Wave 1: Zero-Cost Core & Contract
- TASK-1: Provider contract & ProviderError (`tests/test_provider_contract.py`)
- TASK-2: Mock provider with deterministic scripted responses (`tests/test_mock_client.py`)
- TASK-3: Bridge loop core with `[[BRIDGE_DONE]]` last-line check & 6-round default (`tests/test_bridge_loop.py`)
- TASK-4: CLI entrypoint with `--provider mock`, `--model`, `--prompt`, `--max-rounds` (`tests/test_cli.py`)

## Wave 2: Real Available Providers
- TASK-5: OpenAI-compatible transport (`tests/test_openai_compatible_transport.py`)
- TASK-6: OpenAI provider (`tests/test_openai_client.py`)
- TASK-7: Gemini provider with multi-key rotation (`tests/test_gemini_client.py`)
- TASK-8: Ollama provider with health-check and connection error diagnostics (`tests/test_ollama_client.py`)
- TASK-9: Provider factory & startup validation (`tests/test_provider_factory.py`)

## Wave 3: Interface & Verification
- TASK-10: Local Web UI Dashboard (`tests/test_ui_server.py`)
- TASK-11: Documentation update in `README.md` and end-to-end verification
