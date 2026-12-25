# Spec 009: Sibling-Level Default Project Output Outside Repo

- GIVEN the repository root at `repo_root` (e.g. `.../agent-bridge`)
- WHEN a default target project directory is resolved without explicit override
- THEN resolve to a sibling folder under `repo_root.parent` (e.g. `repo_root.parent / name`), never inside `repo_root`, while still allowing explicit filesystem overrides.
