"""Ollama Local Inference Client Adapter with Dynamic Model Tag Discovery."""

from typing import List, Optional
import requests
from agent_bridge.constants import (
    DEFAULT_HTTP_TIMEOUT_SECONDS,
    DEFAULT_OLLAMA_MODEL,
    OLLAMA_OPENAI_COMPAT_URL,
    OLLAMA_TAGS_URL,
)
from agent_bridge.exceptions import ProviderError
from agent_bridge.providers.openai_compatible_transport import OpenAICompatibleTransport


class OllamaClient:
    """Client for local Ollama daemon via OpenAI-compatible endpoint with tag matching."""

    def __init__(
        self,
        model: str = DEFAULT_OLLAMA_MODEL,
        api_url: str = OLLAMA_OPENAI_COMPAT_URL,
        endpoint_url: Optional[str] = None,
        timeout_seconds: float = DEFAULT_HTTP_TIMEOUT_SECONDS,
    ):
        self.model = model or DEFAULT_OLLAMA_MODEL
        self._api_url = endpoint_url or api_url or OLLAMA_OPENAI_COMPAT_URL
        self._timeout_seconds = timeout_seconds
        self._transport = OpenAICompatibleTransport(
            endpoint_url=self._api_url,
            timeout_seconds=timeout_seconds,
            provider_label="Ollama Local",
        )

    @staticmethod
    def list_installed_models(tags_url: str = OLLAMA_TAGS_URL) -> List[str]:
        """Queries local Ollama tags API and returns a list of installed model names."""
        try:
            r = requests.get(tags_url, timeout=2.0)
            if r.status_code == 200:
                data = r.json()
                return [m["name"] for m in data.get("models", []) if "name" in m]
        except Exception:
            pass
        return []

    def check_health(self) -> bool:
        """Verifies that the local Ollama daemon is reachable."""
        try:
            base_url = self._api_url.rsplit("/v1", 1)[0]
            r = requests.get(base_url, timeout=2.0)
            return r.status_code == 200
        except Exception:
            return False

    def _resolve_model_name(self, requested_model: str) -> str:
        """Resolves generic model name (e.g. 'qwen2.5-coder') to an installed tag if available."""
        installed = self.list_installed_models()
        if not installed or requested_model in installed:
            return requested_model

        # Fuzzy match prefix (e.g. "qwen2.5-coder" matches "qwen2.5-coder:1.5b" or "qwen2.5-coder:7b")
        for m in installed:
            if m.startswith(requested_model + ":"):
                return m
            if requested_model.startswith(m.split(":")[0]):
                return m
        return requested_model

    def send(
        self,
        message: str,
        model: Optional[str] = None,
    ) -> str:
        """Sends message to local Ollama daemon and returns response text."""
        raw_model = model or self.model or DEFAULT_OLLAMA_MODEL
        chosen_model = self._resolve_model_name(raw_model)

        try:
            return self._transport.send(message=message, model=chosen_model, api_key="ollama")
        except ProviderError as exc:
            err_msg = str(exc)
            if "Network error" in err_msg or "timed out" in err_msg:
                raise ProviderError(
                    f"Could not connect to Ollama daemon at {self._api_url}. "
                    "Ensure Ollama is running (`ollama serve`) and the model is downloaded."
                ) from exc
            if "404" in err_msg or "not found" in err_msg.lower():
                installed = self.list_installed_models()
                installed_str = ", ".join(installed) if installed else "none"
                raise ProviderError(
                    f"Model '{raw_model}' not found in Ollama. "
                    f"Installed local models: [{installed_str}]. "
                    f"Run `ollama pull {raw_model}` or select an installed model from the list."
                ) from exc
            raise exc
