import re
MAX_UI_EVENTS = 500
from pathlib import Path
"""Lightweight Web UI Server for Agent Bridge with Comprehensive Telemetry & System Logs."""

from datetime import datetime
import json
import os
import threading
import traceback
from http.server import HTTPServer, SimpleHTTPRequestHandler
from typing import Any, Dict, List, Optional
from urllib.parse import parse_qs, urlparse
from agent_bridge.antigravity_adapter import AntigravityAdapter
from agent_bridge.bridge_loop import BridgeLoop, LoopEvent, LoopResult
from agent_bridge.cli_pool.factory import CliFactory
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
    PROVIDER_MODELS_CATALOG,
    SUPPORTED_PROVIDERS,
)
from agent_bridge.providers.factory import ProviderFactory
from agent_bridge.jsonl_logger import PingPongJsonlLogger

_active_lock = threading.Lock()
_events_queue: List[Dict[str, Any]] = []
_is_running: bool = False
_abort_requested: bool = False
_active_agent: str = "Idle"
_current_round: int = 0

# Display labels for the worker (CLI) side of the bridge loop.
# The UI renders these in the chat stream header (sender � receiver),
# so they must reflect whatever worker_cli the user actually picked.
_WORKER_DISPLAY_LABELS = {
    "antigravity": "ANTIGRAVITY CLI",
    "claude": "CLAUDE CODE CLI",
    "copilot": "COPILOT CLI",
    "aider": "AIDER CLI",
    "llm": "LLM CLI",
    "custom": "CUSTOM CLI",
}


def _emit_log(level: str, source: str, message: str, meta: Optional[Dict[str, Any]] = None):
    """Appends a structured log event to the global telemetry stream."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    safe_msg = _ui_redact(str(message))
    safe_meta = meta or {}
    with _active_lock:
        _events_queue.append({
            "type": "log_line",
            "level": level.upper(),
            "source": source,
            "message": safe_msg,
            "timestamp": timestamp,
            "meta": safe_meta,
        })
        limit = globals().get("MAX_UI_EVENTS", 500)
        if isinstance(limit, int) and limit > 0 and len(_events_queue) > limit:
            del _events_queue[:-limit]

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
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/api/browse_dir":
            try:
                import tkinter as tk
                from tkinter import filedialog
                root = tk.Tk()
                root.withdraw()
                root.attributes('-topmost', True)
                folder_path = filedialog.askdirectory(parent=root, title="Select Project Directory")
                root.destroy()
                return self._send_json({"path": folder_path})
            except Exception as e:
                return self._send_json({"error": str(e)}, 500)

        if parsed.path == "/api/status":
            env_config = BridgeConfig.load_from_env()
            detected_providers = {
                "mock": True,
                "gemini": len(env_config.gemini_api_keys) > 0,
                "openai": bool(env_config.openai_api_key),
                "grok": bool(env_config.grok_api_key),
                "deepseek": bool(env_config.deepseek_api_key),
                "openrouter": bool(env_config.openrouter_api_key),
                "mistral": bool(env_config.mistral_api_key),
                "claude": bool(env_config.anthropic_api_key),
                "perplexity": bool(env_config.perplexity_api_key),
                "ollama": True,
            }
            detected_clis = CliFactory.detect_available_clis()

            with _active_lock:
                running = _is_running
                current_round = _current_round
                active_agent = _active_agent

            # Dynamically fetch local Ollama models if running
            dynamic_catalog = dict(PROVIDER_MODELS_CATALOG)
            try:
                from agent_bridge.providers.ollama_client import OllamaClient
                local_ollama = OllamaClient.list_installed_models()
                if local_ollama:
                    dynamic_catalog["ollama"] = [{"id": m, "name": f"{m} (Installed Locally)"} for m in local_ollama]
            except Exception:
                pass

            return self._send_json({
                "status": "running" if running else "idle",
                "current_round": current_round,
                "active_agent": active_agent,
                "current_directory": os.getcwd(),
                "detected_providers": detected_providers,
                "detected_clis": detected_clis,
                "gemini_keys_count": len(env_config.gemini_api_keys),
                "supported_providers": list(SUPPORTED_PROVIDERS),
                "models_catalog": dynamic_catalog,
                "default_models": {
                    "gemini": env_config.get_effective_model() if env_config.provider == "gemini" else (os.environ.get("GEMINI_MODEL") or "gemini-3.1-pro-preview"),
                    "openai": os.environ.get("OPENAI_MODEL") or "gpt-4o",
                    "grok": os.environ.get("GROK_MODEL") or "grok-2-latest",
                    "deepseek": os.environ.get("DEEPSEEK_MODEL") or "deepseek-chat",
                    "openrouter": os.environ.get("OPENROUTER_MODEL") or "anthropic/claude-3.7-sonnet",
                    "mistral": os.environ.get("MISTRAL_MODEL") or "codestral-latest",
                    "claude": os.environ.get("CLAUDE_MODEL") or "claude-3-7-sonnet-20250219",
                    "ollama": os.environ.get("OLLAMA_MODEL") or "qwen2.5-coder",
                    "mock": "mock-agent-v1",
                },
            })

        if parsed.path == "/api/events":
            query = parse_qs(parsed.query)
            since_idx = int(query.get("since", ["0"])[0])
            with _active_lock:
                events = _events_queue[since_idx:]
                total = len(_events_queue)
                running = _is_running
                active_agent = _active_agent
                current_round = _current_round

            return self._send_json({
                "events": events,
                "next_idx": total,
                "running": running,
                "active_agent": active_agent,
                "current_round": current_round,
            })

        # Serve static dashboard files
        return super().do_GET()

    def do_POST(self):
        global _is_running, _abort_requested, _events_queue, _current_round, _active_agent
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

            worker_cli = data.get("worker_cli", "antigravity").lower().strip()
            custom_cli_cmd = data.get("custom_cli_command", "").strip()
            provider = data.get("provider", PROVIDER_MOCK)
            model = data.get("model")
            project_dir = data.get("project_dir", "").strip()
            if not project_dir:
                sibling_name = str(data.get("sibling_project_name", "") or os.environ.get("BRIDGE_SIBLING_PROJECT_NAME", "")).strip()
                if sibling_name:
                    try:
                        from agent_bridge.constants import resolve_sibling_project_dir
                        project_dir = str(resolve_sibling_project_dir(Path(__file__).resolve().parents[3], sibling_name))
                    except Exception:
                        project_dir = ""
            project_dir = project_dir or os.getcwd()
            if project_dir and not os.path.exists(project_dir):
                try:
                    os.makedirs(project_dir, exist_ok=True)
                except Exception as e:
                    return self._send_json({"error": f"Failed to create project directory: {e}"}, HTTP_STATUS_BAD_REQUEST)
            stop_word = DEFAULT_STOP_WORD
            max_rounds = int(data.get("max_rounds", DEFAULT_MAX_ROUNDS))
            
            env_config = BridgeConfig.load_from_env()
            cli_timeout_seconds = float(data.get("cli_timeout_seconds", env_config.cli_timeout_seconds))
            first_turn = data.get("first_turn", "cli")

            config = BridgeConfig(
                worker_cli=worker_cli,
                custom_cli_command=custom_cli_cmd,
                provider=provider,
                model=model or env_config.get_effective_model(),
                stop_word=stop_word,
                max_rounds=max_rounds,
                cli_timeout_seconds=cli_timeout_seconds,
                project_dir=project_dir,
                openai_api_key=env_config.openai_api_key,
                gemini_api_keys=env_config.gemini_api_keys,
                grok_api_key=env_config.grok_api_key,
                deepseek_api_key=env_config.deepseek_api_key,
                openrouter_api_key=env_config.openrouter_api_key,
                mistral_api_key=env_config.mistral_api_key,
                anthropic_api_key=env_config.anthropic_api_key,
                perplexity_api_key=env_config.perplexity_api_key,
                ollama_url=env_config.ollama_url,
            )

            cli_display_name = _WORKER_DISPLAY_LABELS.get(worker_cli, f"{worker_cli.upper()} CLI")

            with _active_lock:
                if _is_running:
                    return self._send_json({
                        "error": "A bridge loop is already running in background. Click 'Stop' or wait for it to complete."
                    }, HTTP_STATUS_BAD_REQUEST)
                _is_running = True
                _abort_requested = False
                _current_round = 1
                _active_agent = cli_display_name if first_turn == "cli" else provider_display
                _events_queue = []

            _emit_log("INFO", "SYSTEM", f"Bridge loop initialized. Route: [{cli_display_name} ➔ {provider.upper()}]. Context: {project_dir}")
            _emit_log("INFO", "CONFIG", f"Model: {config.get_effective_model()} | Max Rounds: {max_rounds} | Stop Word: {stop_word}")

            def _background_worker():
                global _is_running, _current_round, _active_agent
                try:
                    _emit_log("INFO", "PROVIDER", f"Initializing provider client for '{provider}'...")
                    provider_adapter = ProviderFactory.create(config)
                    provider_display = f"{provider.upper()} ({config.get_effective_model()})"

                    def _stream_logger(chunk_line: str):
                        with _active_lock:
                            _events_queue.append({
                                "type": "stream_chunk",
                                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                                "line": chunk_line,
                            })

                    _emit_log("INFO", "CLI", f"Setting up {worker_cli.upper()} runner (workspace: {project_dir})...")

                    if provider == PROVIDER_MOCK and worker_cli == "mock":
                        def _mock_runner(msg, project_dir=None, stream_cb=None):
                            ctx = f" in {project_dir}" if project_dir else ""
                            if stream_cb:
                                stream_cb("Analyzing project files and workspace...")
                                stream_cb("Executing plan and verifying test suite...")
                            return f"[{cli_display_name}{ctx}] Task received: '{msg[:40]}...'. Changes implemented."
                        cli_adapter = AntigravityAdapter(
                            runner=_mock_runner,
                            project_dir=project_dir,
                            stream_cb=_stream_logger,
                        )
                    else:
                        cli_runner_instance = CliFactory.create(
                            cli_type=worker_cli,
                            custom_command=custom_cli_cmd,
                            timeout_seconds=config.cli_timeout_seconds,
                            stream_cb=_stream_logger,
                        )
                        cli_adapter = AntigravityAdapter(
                            runner=cli_runner_instance.run,
                            project_dir=project_dir,
                            stream_cb=_stream_logger,
                        )

                    def _on_turn_start_cb(round_idx, sender, receiver):
                        global _current_round, _active_agent
                        with _active_lock:
                            _current_round = round_idx
                            _active_agent = sender
                        _emit_log("INFO", "LOOP", f"=== Round {round_idx} Turn Start: [{sender} ➔ {receiver}] ===")

                    def _progress_cb(event: LoopEvent):
                        with _active_lock:
                            _events_queue.append({
                                "type": "round",
                                "round": event.round_idx,
                                "sender": event.sender,
                                "receiver": event.receiver,
                                "sent": event.sent_message,
                                "received": event.received_message,
                                "timestamp": event.timestamp,
                                "duration_seconds": event.duration_seconds,
                                "char_count": len(event.received_message),
                            })
                        _emit_log("INFO", "EXCHANGE", f"Round {event.round_idx} finished in {event.duration_seconds}s. Transferred {len(event.received_message)} chars.")
                        persist_round_jsonl(event)

                    loop = BridgeLoop(
                        antigravity_adapter=cli_adapter,
                        perplexity_adapter=provider_adapter,
                        stop_word=stop_word,
                        max_rounds=max_rounds,
                        progress_callback=_progress_cb,
                        on_turn_start=_on_turn_start_cb,
                        provider_name=provider_display,
                        worker_label=cli_display_name,
                    )
                    first_party = "antigravity" if first_turn in ("cli", "antigravity") else "perplexity"
                    _emit_log("INFO", "LOOP", f"Starting bi-directional loop. First turn: {first_party.upper()}")
                    result: LoopResult = loop.run(initial_prompt=prompt, first_turn=first_party)

                    with _active_lock:
                        _events_queue.append({
                            "type": "finished",
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "stopped_by_stop_word": result.stopped_by_stop_word,
                            "max_rounds_reached": result.max_rounds_reached,
                            "total_rounds": result.total_rounds,
                            "final_message": result.final_message,
                        })
                    _emit_log("INFO", "FINISH", f"Bridge loop concluded. Total Rounds: {result.total_rounds}, Stopped by marker: {result.stopped_by_stop_word}")

                except Exception as exc:
                    err_msg = str(exc)
                    tb_str = traceback.format_exc()
                    _emit_log("ERROR", "EXCEPTION", f"Fatal error in bridge loop: {err_msg}", {"traceback": tb_str})
                    with _active_lock:
                        _events_queue.append({
                            "type": "error",
                            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                            "message": err_msg,
                        })
                finally:
                    with _active_lock:
                        _is_running = False
                        _active_agent = "Idle"
                    _emit_log("INFO", "SYSTEM", "Bridge worker thread terminated. State reset to Idle.")

            t = threading.Thread(target=_background_worker, daemon=True)
            t.start()

            return self._send_json({"status": "started"})

        if parsed.path == "/api/stop" or parsed.path == "/api/reset":
            with _active_lock:
                _abort_requested = True
                _is_running = False
                _active_agent = "Idle"
                _events_queue.append({
                    "type": "finished",
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "stopped_by_stop_word": False,
                    "max_rounds_reached": False,
                    "total_rounds": 0,
                    "final_message": "Execution halted by user request.",
                })
            _emit_log("WARN", "USER", "User requested abort of running bridge execution.")
            return self._send_json({"status": "stopped"})

        self.send_error(HTTP_STATUS_NOT_FOUND, "Endpoint not found")


def start_ui_server(host: str = DEFAULT_UI_HOST, port: int = DEFAULT_UI_PORT):
    """Starts the Agent Bridge local Web UI server."""
    server = HTTPServer((host, port), BridgeRequestHandler)
    print(f"Agent Bridge Web UI serving at http://{host}:{port}", flush=True)
    print("Press ESC or Ctrl+C to stop the server.", flush=True)
    
    def _listen_esc():
        import sys
        if sys.platform == "win32":
            import msvcrt
            import time
            while True:
                if msvcrt.kbhit():
                    ch = msvcrt.getch()
                    if ch == b'\x1b':
                        print("\nESC pressed. Shutting down server...", flush=True)
                        _emit_log("INFO", "SERVER", "ESC pressed. Shutting down server gracefully.")
                        import threading as _t
                        _t.Thread(target=server.shutdown, daemon=True).start()
                        return
                time.sleep(0.1)
                
    t = threading.Thread(target=_listen_esc, daemon=True)
    t.start()

    try:
        server.serve_forever()
    finally:
        server.server_close()
        print("Server socket closed. Port released.", flush=True)


_JSONL_LOG_DIR = Path.home() / ".agent-bridge" / "logs"

def persist_round_jsonl(event, logger=None, log_dir=None):
    target_logger = logger if logger is not None else globals().get("_jsonl_logger")
    if target_logger is None:
        try:
            from agent_bridge.jsonl_logger import PingPongJsonlLogger
            base_dir = Path(log_dir) if log_dir is not None else Path(_JSONL_LOG_DIR)
            base_dir.mkdir(parents=True, exist_ok=True)
            target_logger = PingPongJsonlLogger(base_dir / "session.jsonl", session_id="ui-session")
            globals()["_jsonl_logger"] = target_logger
        except Exception:
            return None
    try:
        return target_logger.log_round(
            round_num=getattr(event, 'round_idx', 0),
            sender=getattr(event, 'sender', ''),
            receiver=getattr(event, 'receiver', ''),
            prompt=getattr(event, 'sent_message', ''),
            received=getattr(event, 'received_message', ''),
            duration_seconds=float(getattr(event, 'duration_seconds', 0.0)),
            exit_code=getattr(event, 'exit_code', None),
            stderr=getattr(event, 'stderr', ''),
            command=getattr(event, 'command', None),
        )
    except Exception:
        return None

_SECRET_PATTERNS_UI = [
    re.compile(r"sk-(?:proj-|live-|ant-)?[A-Za-z0-9_-]{8,}"),
    re.compile(r"xai-[A-Za-z0-9_-]{8,}"),
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
]
def _ui_redact(val: str) -> str:
    out = val
    for pat in _SECRET_PATTERNS_UI:
        out = pat.sub("[REDACTED]", out)
    return out
