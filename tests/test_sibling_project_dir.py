from pathlib import Path
from agent_bridge.constants import resolve_sibling_project_dir


def test_resolve_sibling_project_dir_returns_sibling_of_repo(tmp_path: Path):
    repo_root = tmp_path / "agent-bridge"
    repo_root.mkdir()
    resolved = Path(resolve_sibling_project_dir(repo_root, "hotels-data"))
    assert resolved == tmp_path / "hotels-data"
    assert resolved.parent == repo_root.parent
