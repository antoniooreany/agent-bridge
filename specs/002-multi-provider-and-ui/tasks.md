# Tasks: Multi-Provider Support & Web Dashboard

Version: 1.0.0
Feature: 002-multi-provider-and-ui

## TASK-13: Provider Base & Mock Client
- Red: `tests/test_mock_client.py`
- Green: `src/agent_bridge/providers/mock_client.py`

## TASK-14: OpenAI & Claude Clients
- Red: `tests/test_openai_client.py`, `tests/test_claude_client.py`
- Green: `src/agent_bridge/providers/openai_client.py`, `src/agent_bridge/providers/claude_client.py`

## TASK-15: Gemini Multi-Key Rotation Client
- Red: `tests/test_gemini_client.py`
- Green: `src/agent_bridge/providers/gemini_client.py`

## TASK-16: Ollama Client
- Red: `tests/test_ollama_client.py`
- Green: `src/agent_bridge/providers/ollama_client.py`

## TASK-17: Provider Factory & Config Updates
- Red: `tests/test_provider_factory.py`
- Green: `src/agent_bridge/providers/factory.py`, `src/agent_bridge/config.py`

## TASK-18: Web UI Server & Endpoints
- Red: `tests/test_ui_server.py`
- Green: `src/agent_bridge/ui/server.py`, `src/agent_bridge/ui/static/index.html`

## TASK-19: CLI Integration with --provider and --ui
- Red: `tests/test_cli.py` (updated)
- Green: `src/agent_bridge/cli.py`

## TASK-20: Final Verification & Documentation
- Green: Update `README.md`, run full test suite.
