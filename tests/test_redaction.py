"""Tests for central secret redaction."""

import pytest

from agent_bridge.jsonl_logger import PingPongJsonlLogger
from agent_bridge.redaction import redact_command, redact_data, redact_text


PROVIDER_TOKENS = (
    "sk-proj-abcdefgh12345678",
    "AIzaSyA1234567890abcdef",
    "ghp_Abcdef1234567890abcdef",
    "gho_Abcdef1234567890abcdef",
    "github_pat_Abcdef1234567890abcdef",
    "xai-Abcdef1234567890",
    "pplx-Abcdef1234567890",
    "gsk_Abcdef1234567890abcdef",
)


@pytest.mark.parametrize("token", PROVIDER_TOKENS)
def test_redact_text_masks_provider_tokens(token):
    result = redact_text(f"value {token} end")
    assert token not in result
    assert "[REDACTED]" in result
    assert result.startswith("value ") and result.endswith(" end")


@pytest.mark.parametrize(
    "text, secret",
    (
        ("Authorization: Bearer abc.def-123", "abc.def-123"),
        ("api_key=SECRET123", "SECRET123"),
        ("token: SECRET123", "SECRET123"),
        ("password=SECRET123", "SECRET123"),
    ),
)
def test_redact_text_masks_bearer_and_key_value_pairs(text, secret):
    result = redact_text(text)
    assert secret not in result
    assert "[REDACTED]" in result


def test_redact_command_masks_flags_inline_and_known_tokens():
    command = [
        "opencode",
        "run",
        "--token",
        "ghp_SecretValue123456",
        "--api-key=another-secret",
        "prompt token=SECRET123",
        "Authorization: Bearer abc.def-123",
    ]
    result = redact_command(command)
    joined = " ".join(result)
    assert "ghp_SecretValue123456" not in joined
    assert "another-secret" not in joined
    assert "SECRET123" not in joined
    assert "abc.def-123" not in joined
    assert result[2] == "--token"
    assert result[3] == "[REDACTED]"


def test_redact_data_walks_nested_payloads():
    payload = {
        "token": "xai-Abcdef1234567890",
        "nested": {"list": ["ok", "api_key=SECRET123", 7, None]},
    }
    result = redact_data(payload)
    assert result["token"] == "[REDACTED]"
    assert result["nested"]["list"][0] == "ok"
    assert "SECRET123" not in result["nested"]["list"][1]
    assert result["nested"]["list"][2] == 7
    assert result["nested"]["list"][3] is None


def test_jsonl_logger_redacts_extra_payload(tmp_path):
    logger = PingPongJsonlLogger(tmp_path / "extra.jsonl", session_id="s-extra")
    record = logger.log_round(
        round_num=1,
        sender="cli",
        receiver="ai",
        prompt="ok",
        received="done",
        duration_seconds=0.1,
        extra={"note": "pplx-Abcdef1234567890", "nested": {"headers": "Bearer abc.def-123"}},
    )
    raw = (tmp_path / "extra.jsonl").read_text(encoding="utf-8")
    assert "pplx-Abcdef1234567890" not in raw
    assert "abc.def-123" not in raw
    assert record["extra"]["note"] == "[REDACTED]"
