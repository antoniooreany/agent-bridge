"""Command Line Interface for Agent Bridge."""

import argparse
import os
import sys
import webbrowser
from typing import List, Optional

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from agent_bridge.antigravity_adapter import AntigravityAdapter
from agent_bridge.bridge_loop import BridgeLoop, LoopEvent, LoopResult
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_MAX_ROUNDS,
    DEFAULT_UI_HOST,
    DEFAULT_UI_PORT,
    LOG_PREVIEW_LIMIT,
    SUPPORTED_PROVIDERS,
)
from agent_bridge.exceptions import BridgeError
from agent_bridge.providers.factory import ProviderFactory


def _create_progress_logger():
    """Returns a callback function that logs loop progress to stdout with full timestamps and sender/receiver."""
    def _logger(event: LoopEvent) -> None:
        print(f"\n[{event.timestamp}] [Round {event.round_idx}] {event.sender} ➔ {event.receiver} (Duration: {event.duration_seconds}s)")
        preview_sent = (
            (event.sent_message[:LOG_PREVIEW_LIMIT] + "...")
            if len(event.sent_message) > LOG_PREVIEW_LIMIT
            else event.sent_message
        )
        print(f"  📤 Sent ({len(event.sent_message)} chars):\n    {preview_sent}")
        preview_recv = (
            (event.received_message[:LOG_PREVIEW_LIMIT] + "...")
            if len(event.received_message) > LOG_PREVIEW_LIMIT
            else event.received_message
        )
        print(f"  📥 Received ({len(event.received_message)} chars):\n    {preview_recv}")

    return _logger


def main(argv: Optional[List[str]] = None) -> int:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Agent Bridge: Automated bi-directional loop between Antigravity CLI and external AI providers."
    )
    parser.add_argument(
        "--prompt",
        "-p",
        help="Initial prompt to start the conversation.",
    )
    parser.add_argument(
        "--provider",
        choices=list(SUPPORTED_PROVIDERS),
        help="AI Provider backend: mock, openai, gemini, ollama.",
    )
    parser.add_argument(
        "--model",
        "-m",
        help="Model name to use (e.g. gemini-2.5-pro, gpt-4o, qwen2.5-coder).",
    )
    parser.add_argument(
        "--project-dir",
        "-d",
        help="Target workspace / project directory for Antigravity CLI context (default: current working directory).",
    )
    parser.add_argument(
        "--gemini-keys",
        help="Comma-separated list of Google Gemini API keys for automatic round-robin rotation.",
    )
    parser.add_argument(
        "--first-turn",
        "-f",
        choices=["antigravity", "ai"],
        default="antigravity",
        help="Which side processes the initial prompt first (default: antigravity).",
    )
    parser.add_argument(
        "--stop-word",
        "-s",
        help="Exact stop token that signals completion (default: [[BRIDGE_DONE]]).",
    )
    parser.add_argument(
        "--max-rounds",
        type=int,
        help="Maximum number of conversation rounds before emergency halt (default: 6).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        help="Delay in seconds between rounds (default: 1.0).",
    )
    parser.add_argument(
        "--ui",
        action="store_true",
        help="Launch the interactive Web Dashboard UI.",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_UI_PORT,
        help=f"Port for Web UI Dashboard (default: {DEFAULT_UI_PORT}).",
    )

    args = parser.parse_args(argv)

    # Launch Web UI if --ui flag specified
    if args.ui:
        from agent_bridge.ui.server import start_ui_server
        print(f"Starting Agent Bridge Web Dashboard on http://{DEFAULT_UI_HOST}:{args.port}...", flush=True)
        try:
            webbrowser.open(f"http://{DEFAULT_UI_HOST}:{args.port}")
        except Exception:
            pass
        start_ui_server(host=DEFAULT_UI_HOST, port=args.port)
        return 0

    if not args.prompt:
        parser.print_help()
        print("\nError: --prompt (-p) is required when not running with --ui.", file=sys.stderr)
        return 1

    try:
        base_config = BridgeConfig.load_from_env()
    except BridgeError as exc:
        print(f"Configuration Error: {exc}", file=sys.stderr)
        return 1

    provider = args.provider or base_config.provider
    stop_word = args.stop_word or base_config.stop_word
    max_rounds = args.max_rounds or base_config.max_rounds
    round_delay = args.delay if args.delay is not None else base_config.round_delay_seconds
    model = args.model or base_config.model
    project_dir = args.project_dir or base_config.project_dir
    if not project_dir:
        try:
            from pathlib import Path
            from agent_bridge.constants import resolve_sibling_project_dir
            sibling_name = os.environ.get("BRIDGE_SIBLING_PROJECT_NAME", "").strip()
            if sibling_name:
                project_dir = str(resolve_sibling_project_dir(Path(__file__).resolve().parents[2], sibling_name))
        except Exception:
            project_dir = None
    project_dir = project_dir or os.getcwd()
    
    if project_dir and not os.path.exists(project_dir):
        try:
            os.makedirs(project_dir, exist_ok=True)
            print(f"Created new project directory: {project_dir}")
        except Exception as e:
            print(f"Error creating project directory: {e}", file=sys.stderr)
            return 1

    gemini_keys = (
        [k.strip() for k in args.gemini_keys.split(",") if k.strip()]
        if args.gemini_keys
        else base_config.gemini_api_keys
    )

    config = BridgeConfig(
        provider=provider,
        model=model,
        stop_word=stop_word,
        max_rounds=max_rounds,
        round_delay_seconds=round_delay,
        project_dir=project_dir,
        openai_api_key=base_config.openai_api_key,
        gemini_api_keys=gemini_keys,
        anthropic_api_key=base_config.anthropic_api_key,
        perplexity_api_key=base_config.perplexity_api_key,
        ollama_url=base_config.ollama_url,
    )

    try:
        provider_adapter = ProviderFactory.create(config)
    except BridgeError as exc:
        print(f"Provider Configuration Error: {exc}", file=sys.stderr)
        return 1

    if provider == "mock":
        def _mock_agy_runner(msg, project_dir=None):
            ctx = f" in {project_dir}" if project_dir else ""
            return (
                f"[Antigravity CLI{ctx}] Received prompt: '{msg[:40]}...'. "
                "Performing read-only project audit."
            )
        antigravity_adapter = AntigravityAdapter(runner=_mock_agy_runner, project_dir=project_dir)
    else:
        antigravity_adapter = AntigravityAdapter(project_dir=project_dir)

    progress_logger = _create_progress_logger()

    loop = BridgeLoop(
        antigravity_adapter=antigravity_adapter,
        perplexity_adapter=provider_adapter,
        stop_word=stop_word,
        max_rounds=max_rounds,
        round_delay_seconds=round_delay,
        progress_callback=progress_logger,
        provider_name=f"{provider.upper()} ({config.get_effective_model()})",
    )

    print("=" * 60)
    print(f"Agent Bridge: Initiating autonomous interaction loop")
    print(f"  Project Context:{project_dir}")
    print(f"  AI Provider:    {provider.upper()} ({config.get_effective_model()})")
    print(f"  Starting Party: {args.first_turn.upper()}")
    print(f"  Stop Word:      {stop_word}")
    print(f"  Max Rounds:     {max_rounds}")
    print("=" * 60)

    first_turn = "antigravity" if args.first_turn == "antigravity" else "perplexity"
    
    def _listen_esc_cli():
        import sys
        if sys.platform == "win32":
            import msvcrt
            import time
            while True:
                if msvcrt.kbhit():
                    ch = msvcrt.getch()
                    if ch == b'\x1b':
                        print("\nESC pressed. Aborting Agent Bridge loop...", flush=True)
                        import os
                        os._exit(0)
                time.sleep(0.1)

    import threading
    t = threading.Thread(target=_listen_esc_cli, daemon=True)
    t.start()

    try:
        result: LoopResult = loop.run(
            initial_prompt=args.prompt,
            first_turn=first_turn,
        )
    except BridgeError as exc:
        print(f"\nBridge Execution Error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"\nUnexpected Error: {exc}", file=sys.stderr)
        return 1

    print("\n" + "=" * 60)
    if result.stopped_by_stop_word:
        print(f"SUCCESS: STOP WORD DETECTED (Rounds: {result.total_rounds})")
    else:
        print(f"HALTED: MAX ROUNDS CEILING REACHED (Rounds: {result.total_rounds})")
    print("=" * 60)
    print("\n===== FINAL RESULT =====")
    print(result.final_message)
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
