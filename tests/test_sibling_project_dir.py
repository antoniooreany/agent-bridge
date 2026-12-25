"""TDD tests for sibling-level default project output outside the repository."""

from pathlib import Path
from agent_bridge.constants import resolve_sibling_project_dir


def test_resolve_sibling_project_dir_stays_outside_repo(tmp_path: Path):
    repo_root = tmp_path / "agent-bridge"
    repo_root.mkdir()

    target = resolve_sibling_project_dir(repo_root, "football-game")
    assert target == tmp_path / "football-game"
    assert repo_root not in target.parents
    assert target != repo_root
