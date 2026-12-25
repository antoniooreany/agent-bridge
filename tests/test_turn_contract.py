import hashlib
import json
from pathlib import Path
import pytest

jsonschema = pytest.importorskip("jsonschema")

SCHEMA_PATH = Path(__file__).resolve().parents[1] / "specs" / "004-sdd-tdd-ping-pong" / "contracts" / "turn.schema.json"


def load_schema() -> dict:
    return json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))


def turn_fingerprint(turn: dict) -> str:
    payload = json.dumps(
        {
            "verdict": turn["verdict"],
            "artifacts": sorted(turn.get("artifacts", [])),
            "next_prompt": turn["next_prompt"].strip(),
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def should_stop_loop(turns: list[dict], max_rounds: int, stagnation_limit: int = 2) -> tuple[bool, str]:
    if len(turns) >= max_rounds:
        return True, "max_rounds_reached"
    if turns and turns[-1]["verdict"] in {"approved", "blocked"}:
        return True, f"terminal_verdict:{turns[-1]['verdict']}"
    fps = [turn_fingerprint(t) for t in turns[-stagnation_limit:]]
    if len(fps) == stagnation_limit and len(set(fps)) == 1:
        return True, "stagnation_detected"
    return False, "continue"


def test_schema_is_valid_draft_2020_12():
    schema = load_schema()
    jsonschema.Draft202012Validator.check_schema(schema)


def test_valid_turn_passes_contract():
    validator = jsonschema.Draft202012Validator(load_schema())
    turn = {
        "session_id": "sess-001",
        "round": 1,
        "sender": "opencode-cli",
        "receiver": "perplexity-cli",
        "verdict": "continue",
        "artifacts": ["src/pong.py"],
        "next_prompt": "Review edge cases and write unit tests.",
    }
    assert list(validator.iter_errors(turn)) == []


@pytest.mark.parametrize("bad_verdict", ["maybe", "done", "", None])
def test_invalid_verdict_rejected(bad_verdict):
    validator = jsonschema.Draft202012Validator(load_schema())
    turn = {
        "session_id": "sess-001",
        "round": 1,
        "sender": "opencode-cli",
        "receiver": "gemini",
        "verdict": bad_verdict,
        "next_prompt": "Continue.",
    }
    assert len(list(validator.iter_errors(turn))) > 0


def test_stop_guards_max_rounds_terminal_and_stagnation():
    base = {
        "session_id": "sess-001",
        "sender": "a",
        "receiver": "b",
        "verdict": "changes_requested",
        "artifacts": ["diff.patch"],
        "next_prompt": "Fix null check.",
    }
    t1 = dict(base, round=1)
    t2 = dict(base, round=2)
    assert should_stop_loop([t1], max_rounds=5) == (False, "continue")
    assert should_stop_loop([t1, t2], max_rounds=5, stagnation_limit=2) == (True, "stagnation_detected")
    assert should_stop_loop([t1, t2, t1], max_rounds=3, stagnation_limit=5) == (True, "max_rounds_reached")
    assert should_stop_loop([dict(base, round=2, verdict="approved")], max_rounds=5) == (True, "terminal_verdict:approved")