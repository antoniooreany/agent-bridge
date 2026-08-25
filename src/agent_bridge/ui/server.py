"""Lightweight Web UI Server for Agent Bridge."""

import json
import os
import threading
from http.server import HTTPServer, SimpleHTTPRequestHandler
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse
from agent_bridge.antigravity_adapter import AntigravityAdapter
from agent_bridge.bridge_loop import BridgeLoop, LoopResult
from agent_bridge.config import BridgeConfig
from agent_bridge.constants import (
    DEFAULT_UI_HOST,
    DEFAULT_UI_PORT,
    HTTP_STATUS_BAD_REQUEST,
    HTTP_STATUS_NOT_FOUND,
    HTTP_STATUS_OK,
    SUPPORTED_PROVIDERS,
)
from agent_bridge.providers.factory import ProviderFactory

# Global state for background bridge execution
_active_lock = threading.Lock()
_active_thread: Optional[threading.Thread] = None
_events_queue: List[Dict[str, Any]] = []
_is_running: bool = False
_abort_requested: bool = False


class BridgeRequestHandler(SimpleHTTPRequestHandler):
    """Handles REST API and serves the dashboard static frontend."""

    def __init__(self, *args, **kwargs):
        static_dir = os.path.join(os.path.dirname(__file__), "static")
        super().__init__(*args, directory=static_dir, **kwargs)

    def _send_json(self, data: Any, status_code: int = HTTP_STATUS_OK):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/status":
            env_config = BridgeConfig.load_from_env()
            detected = {
                "mock": True,
                "openai": bool(env_config.openai_api_key),
                "gemini": len(env_config.gemini_api_keys) > 0,
                "ollama": True,
                "claude": bool(env_config.anthropic_api_key),
                "perplexity": bool(env_config.perplexity_api_key),
            }
            with _active_lock:
                running = _is_running

            return self._send_json({
                "status": "running" if running else "idle",
                "detected_providers": detected,
                "gemini_keys_count": len(env_config.gemini_api_keys),
                "supported_providers": list(SUPPORTED_PROVIDERS),
            })

        if parsed.path == "/api/events":
            query = parse_qs(parsed.query)
            since_idx = int(query.get("since", ["0"])[0])
            with _active_lock:
                events = _events_queue[since_idx:]
                total = len(_events_queue)
                running = _is_running

            return self._send_json({
                "events": events,
                "next_idx": total,
                "running": running,
            })

        # Serve static dashboard files
        return super().do_GET()

    def do_POST(self):
        global _is_running, _abort_requested, _events_queue
        parsed = urlparse(self.path)

        if parsed.path == "/api/run":
            length = int(self.headers.get("Content-Length", 0))
            body_raw = self.rfile.read(length).decode("utf-8")
            try:
                data = json.loads(body_raw) if body_raw else {}
            except Exception:
                return self._send_json({"error": "Invalid JSON"}, HTTP_STATUS_BAD_REQUEST)

            prompt = data.get("prompt", "").strip()
            if not prompt:
                return self._send_json({"error": "Prompt cannot be empty"}, HTTP_STATUS_BAD_REQUEST)

            provider = data.get("provider", "mock")
            model = data.get("model")
            stop_word = data.get("stop_word", "ЗАВершено")
            max_rounds = int(data.get("max_rounds", 20))
            first_turn = data.get("first_turn", "antigravity")

            gemini_keys = data.get("gemini_keys") or []
            if isinstance(gemini_keys, str):
                gemini_keys = [k.strip() for k in gemini_keys.split(",") if k.strip()]

            # Build config
            env_config = BridgeConfig.load_from_env()
            config = BridgeConfig(
                provider=provider,
                model=model,
                stop_word=stop_word,
                max_rounds=max_rounds,
                openai_api_key=data.get("openai_api_key") or env_config.openai_api_key,
                gemini_api_keys=gemini_keys or env_config.gemini_api_keys,
                anthropic_api_key=data.get("anthropic_api_key") or env_config.anthropic_api_key,
                perplexity_api_key=data.get("perplexity_api_key") or env_config.perplexity_api_key,
                ollama_url=data.get("ollama_url") or env_config.ollama_url,
            )

            # Start execution thread
            with _active_lock:
                if _is_running:
                    return self._send_json({"error": "A bridge loop is already running"}, HTTP_STATUS_BAD_REQUEST)
                _is_running = True
                _abort_requested = False
                _events_queue = []

            def _background_worker():
                global _is_running
                try:
                    provider_adapter = ProviderFactory.create(config)
                    antigravity_adapter = AntigravityAdapter()

                    def _progress_cb(round_idx, party, sent, recv):
                        with _active_lock:
                            _events_queue.append({
                                "type": "round",
                                "round": round_idx,
                                "party": party,
                                "sent": sent,
                                "received": recv,
                            })

                    loop = BridgeLoop(
                        antigravity_adapter=antigravity_adapter,
                        perplexity_adapter=provider_adapter,
                        stop_word=stop_word,
                        max_rounds=max_rounds,
                        progress_callback=_progress_cb,
                    )
                    first_party = "antigravity" if first_turn == "antigravity" else "perplexity"
                    result: LoopResult = loop.run(initial_prompt=prompt, first_turn=first_party)

                    with _active_lock:
                        _events_queue.append({
                            "type": "finished",
                            "stopped_by_stop_word": result.stopped_by_stop_word,
                            "max_rounds_reached": result.max_rounds_reached,
                            "total_rounds": result.total_rounds,
                            "final_message": result.final_message,
                        })
                except Exception as exc:
                    with _active_lock:
                        _events_queue.append({
                            "type": "error",
                            "message": str(exc),
                        })
                finally:
                    with _active_lock:
                        _is_running = False

            t = threading.Thread(target=_background_worker, daemon=True)
            t.start()

            return self._send_json({"status": "started"})

        if parsed.path == "/api/stop":
            with _active_lock:
                _abort_requested = True
            return self._send_json({"status": "stopping"})

        self.send_error(HTTP_STATUS_NOT_FOUND, "Endpoint not found")


def start_ui_server(host: str = DEFAULT_UI_HOST, port: int = DEFAULT_UI_PORT):
    """Starts the Agent Bridge local Web UI server."""
    server = HTTPServer((host, port), BridgeRequestHandler)
    print(f"Agent Bridge Web UI serving at http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        server.server_close()
