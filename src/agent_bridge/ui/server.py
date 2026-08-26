"""Lightweight Web UI Server for Agent Bridge with Project Context Support."""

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
    DEFAULT_MAX_ROUNDS,
    DEFAULT_STOP_WORD,
    DEFAULT_UI_HOST,
    DEFAULT_UI_PORT,
    HTTP_STATUS_BAD_REQUEST,
    HTTP_STATUS_NOT_FOUND,
    HTTP_STATUS_OK,
    PROVIDER_MOCK,
    SUPPORTED_PROVIDERS,
)
from agent_bridge.providers.factory import ProviderFactory

# Global state for background bridge execution
_active_lock = threading.Lock()
_events_queue: List[Dict[str, Any]] = []
_is_running: bool = False
_abort_requested: bool = False
_current_round: int = 0
_current_party: str = ""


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
            }
            with _active_lock:
                running = _is_running
                current_round = _current_round
                current_party = _current_party

            return self._send_json({
                "status": "running" if running else "idle",
                "current_round": current_round,
                "current_party": current_party,
                "current_directory": os.getcwd(),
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
        global _is_running, _abort_requested, _events_queue, _current_round, _current_party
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

            provider = data.get("provider", PROVIDER_MOCK)
            model = data.get("model")
            project_dir = data.get("project_dir", "").strip() or os.getcwd()
            stop_word = DEFAULT_STOP_WORD
            max_rounds = int(data.get("max_rounds", DEFAULT_MAX_ROUNDS))
            first_turn = data.get("first_turn", "antigravity")

            # Exclusively pull secrets from backend OS environment variables
            env_config = BridgeConfig.load_from_env()
            config = BridgeConfig(
                provider=provider,
                model=model or env_config.model,
                stop_word=stop_word,
                max_rounds=max_rounds,
                project_dir=project_dir,
                openai_api_key=env_config.openai_api_key,
                gemini_api_keys=env_config.gemini_api_keys,
                anthropic_api_key=env_config.anthropic_api_key,
                perplexity_api_key=env_config.perplexity_api_key,
                ollama_url=env_config.ollama_url,
            )

            # Start execution thread
            with _active_lock:
                if _is_running:
                    return self._send_json({
                        "error": "A bridge loop is already running in background. Click 'Stop' or wait for it to complete."
                    }, HTTP_STATUS_BAD_REQUEST)
                _is_running = True
                _abort_requested = False
                _current_round = 0
                _current_party = first_turn
                _events_queue = []

            def _background_worker():
                global _is_running, _current_round, _current_party
                try:
                    provider_adapter = ProviderFactory.create(config)

                    if provider == PROVIDER_MOCK:
                        def _mock_runner(msg, project_dir=None):
                            ctx = f" in {project_dir}" if project_dir else ""
                            return f"[Antigravity CLI{ctx}] Received task: '{msg[:40]}...'. Running audit."
                        antigravity_adapter = AntigravityAdapter(runner=_mock_runner, project_dir=project_dir)
                    else:
                        antigravity_adapter = AntigravityAdapter(project_dir=project_dir)

                    def _progress_cb(round_idx, party, sent, recv):
                        global _current_round, _current_party
                        with _active_lock:
                            _current_round = round_idx
                            _current_party = party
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
                        _current_round = 0
                        _current_party = ""

            t = threading.Thread(target=_background_worker, daemon=True)
            t.start()

            return self._send_json({"status": "started"})

        if parsed.path == "/api/stop" or parsed.path == "/api/reset":
            with _active_lock:
                _abort_requested = True
                _is_running = False
                _current_round = 0
                _current_party = ""
                _events_queue.append({
                    "type": "finished",
                    "stopped_by_stop_word": False,
                    "max_rounds_reached": False,
                    "total_rounds": 0,
                    "final_message": "Execution halted by user request.",
                })
            return self._send_json({"status": "stopped"})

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
