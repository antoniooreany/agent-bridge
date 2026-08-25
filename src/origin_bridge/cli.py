"""Command Line Interface for Origin Bridge."""

import argparse
import sys
from typing import List, Optional
from origin_bridge.antigravity_adapter import AntigravityAdapter
from origin_bridge.bridge_loop import BridgeLoop, LoopResult
from origin_bridge.config import BridgeConfig
from origin_bridge.constants import LOG_PREVIEW_LIMIT
from origin_bridge.exceptions import BridgeError
from origin_bridge.perplexity_client import PerplexityClient


def _create_progress_logger():
    """Returns a callback function that logs loop progress to stdout."""
    def _logger(round_idx: int, party: str, sent_msg: str, received_msg: str) -> None:
        print(f"\n[Round {round_idx}] Forwarded to: {party.upper()}")
        preview_sent = (
            (sent_msg[:LOG_PREVIEW_LIMIT] + "...")
            if len(sent_msg) > LOG_PREVIEW_LIMIT
            else sent_msg
        )
        print(f"  Sent: {preview_sent}")
        preview_recv = (
            (received_msg[:LOG_PREVIEW_LIMIT] + "...")
            if len(received_msg) > LOG_PREVIEW_LIMIT
            else received_msg
        )
        print(f"  Received: {preview_recv}")

    return _logger


def main(argv: Optional[List[str]] = None) -> int:
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Origin Bridge: Automated bi-directional loop between Antigravity CLI and Perplexity API."
    )
    parser.add_argument(
        "--prompt",
        "-p",
        required=True,
        help="Initial prompt to start the conversation.",
    )
    parser.add_argument(
        "--first-turn",
        "-f",
        choices=["antigravity", "perplexity"],
        default="antigravity",
        help="Which side processes the initial prompt first (default: antigravity).",
    )
    parser.add_argument(
        "--stop-word",
        "-s",
        help="Exact case-sensitive stop token that signals completion (default: from config/ЗАВершено).",
    )
    parser.add_argument(
        "--max-rounds",
        "-m",
        type=int,
        help="Maximum number of conversation rounds before emergency halt (default: 20).",
    )
    parser.add_argument(
        "--model",
        help="Perplexity model to use (default: sonar-pro).",
    )
    parser.add_argument(
        "--delay",
        type=float,
        help="Delay in seconds between rounds (default: 1.0).",
    )

    args = parser.parse_args(argv)

    try:
        config = BridgeConfig.load_from_env()
    except BridgeError as exc:
        print(f"Configuration Error: {exc}", file=sys.stderr)
        return 1

    stop_word = args.stop_word or config.stop_word
    max_rounds = args.max_rounds or config.max_rounds
    round_delay = args.delay if args.delay is not None else config.round_delay_seconds
    model = args.model or config.model

    antigravity_adapter = AntigravityAdapter()
    perplexity_client = PerplexityClient(timeout_seconds=config.timeout_seconds)

    # Wrap perplexity client to conform to adapter interface
    class PerplexityAdapterWrapper:
        def send(self, message: str) -> str:
            return perplexity_client.send(
                message=message,
                api_key=config.api_key,
                model=model,
            )

    perplexity_adapter = PerplexityAdapterWrapper()
    progress_logger = _create_progress_logger()

    loop = BridgeLoop(
        antigravity_adapter=antigravity_adapter,
        perplexity_adapter=perplexity_adapter,
        stop_word=stop_word,
        max_rounds=max_rounds,
        round_delay_seconds=round_delay,
        progress_callback=progress_logger,
    )

    print("=" * 60)
    print("Origin Bridge: Initiating autonomous interaction loop")
    print(f"  Starting Party: {args.first_turn.upper()}")
    print(f"  Stop Word: {stop_word}")
    print(f"  Max Rounds: {max_rounds}")
    print("=" * 60)

    try:
        result: LoopResult = loop.run(
            initial_prompt=args.prompt,
            first_turn=args.first_turn,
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
