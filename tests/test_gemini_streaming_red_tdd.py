from __future__ import annotations

import json
from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest

from agent_bridge.providers.factory import ProviderFactory
from agent_bridge.providers.gemini_client import GeminiClient

SECRET_TOKENS = (
    "ghp_FakeGitHubClassicToken1234567890",
    "github_pat_FakeFineGrainedToken1234567890",
    "sk-live-FakeOpenAISecretKey9999999999",
    "AIzaSyFakeGoogleApiKey1234567890",
    "xai-FakeXaiSecretKey1234567890",
    "pplx-FakePerplexityKey1234567890",
    "gsk_FakeGroqSecretKey1234567890",
)


def test_provider_factory_forwards_stream_cb_to_gemini_client() -> None:
    stream_cb = MagicMock()
    factory = ProviderFactory()

    client = factory.create(
        type("Cfg", (), {"provider": "gemini", "gemini_api_keys": ["AIzaSyFirstKey1234567890"], "model": "gemini-2.5-flash", "timeout_seconds": 30})(),
        stream_cb,
    )

    assert isinstance(client, GeminiClient)
    assert getattr(client, "stream_cb", None) is stream_cb or getattr(client, "_stream_cb", None) is stream_cb


def test_gemini_client_streams_chunks_with_utc_metadata() -> None:
    events: list[tuple[str, dict]] = []

    def stream_cb(chunk: str, meta: dict) -> None:
        events.append((chunk, meta))

    client = GeminiClient(api_keys=["AIzaSyFirstKey1234567890"], stream_cb=stream_cb)
    chunks = ["part-1 ", "part-2 ", "part-3"]

    with patch.object(client, "_iter_raw_stream", return_value=iter(chunks), create=True):
        result = client.start_streaming("stream this prompt", run_id="run-001")

    assert result == "part-1 part-2 part-3"
    assert [c for c, _ in events] == chunks
    for idx, (_, meta) in enumerate(events):
        assert meta["run_id"] == "run-001"
        assert meta["chunk_index"] == idx
        parsed = datetime.fromisoformat(meta["timestamp_utc"])
        assert parsed.tzinfo is not None
        assert parsed.utcoffset().total_seconds() == 0


def test_gemini_client_rotates_keys_on_429_and_5xx_without_leaking_secrets(
    caplog: pytest.LogCaptureFixture,
) -> None:
    keys = [
        "AIzaSyKeyZeroSecretValue1111111111",
        "AIzaSyKeyOneSecretValue2222222222",
        "AIzaSyKeyTwoSecretValue3333333333",
    ]
    telemetry_events: list[dict] = []

    def stream_cb(chunk: str, meta: dict) -> None:
        if meta.get("event"):
            telemetry_events.append(meta)

    attempts = iter([
        RuntimeError("HTTP 429 Too Many Requests"),
        RuntimeError("HTTP 503 Service Unavailable"),
        ["recovered-chunk"],
    ])

    def fake_stream_attempt(api_key: str, prompt: str):
        outcome = next(attempts)
        if isinstance(outcome, Exception):
            raise outcome
        return iter(outcome)

    client = GeminiClient(api_keys=keys, stream_cb=stream_cb)

    with (
        caplog.at_level("INFO"),
        patch.object(client, "_open_stream_for_key", side_effect=fake_stream_attempt, create=True),
        patch("time.sleep") as sleep_mock,
    ):
        output = client.start_streaming("retry prompt", run_id="run-retry-1")

    assert output == "recovered-chunk"
    assert sleep_mock.call_count >= 2

    retry_events = [e for e in telemetry_events if e.get("event") == "provider_retry"]
    assert len(retry_events) >= 2
    assert {e.get("key_index") for e in retry_events} >= {0, 1}
    assert all("backoff_s" in e and e["backoff_s"] >= 0 for e in retry_events)

    combined_logs = caplog.text + "\n" + json.dumps(telemetry_events)
    for secret in keys:
        assert secret not in combined_logs


def test_gemini_stream_and_telemetry_redact_all_token_formats(
    tmp_path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    log_file = tmp_path / "run-redact.jsonl"
    captured_payloads: list[object] = []

    def stream_cb(chunk: str, meta: dict) -> None:
        captured_payloads.append((chunk, meta))

    payload_with_secrets = " ".join(
        [
            f"--token={SECRET_TOKENS[0]}",
            f"Authorization: Bearer {SECRET_TOKENS[2]}",
            f"key={SECRET_TOKENS[3]}",
            SECRET_TOKENS[1],
            SECRET_TOKENS[4],
            SECRET_TOKENS[5],
            SECRET_TOKENS[6],
        ]
    )

    client = GeminiClient(
        api_keys=[SECRET_TOKENS[3]],
        stream_cb=stream_cb,
        log_path=log_file,
    )

    with (
        caplog.at_level("DEBUG"),
        patch.object(client, "_iter_raw_stream", return_value=iter([payload_with_secrets]), create=True),
    ):
        client.start_streaming(f"prompt with {SECRET_TOKENS[2]}", run_id="run-redact-1")

    serialized = "\n".join(
        [
            caplog.text,
            json.dumps(captured_payloads, default=str),
            log_file.read_text(encoding="utf-8") if log_file.exists() else "",
        ]
    )

    for token in SECRET_TOKENS:
        assert token not in serialized


