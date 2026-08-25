# Origin Bridge

Origin Bridge is an automated bi-directional bridge between **Antigravity CLI** and **Perplexity API**.

## Architecture & Principles
- **Specification First**: See `docs/SPECIFICATION.md`
- **TDD (Test-Driven Development)**: Red-Green-Refactor with 100% unit test coverage.
- **Gitflow**: Strict branch-based feature delivery (`main`, `develop`, `feature/*`).
- **No Magic Numbers**: Centralized constants in `src/origin_bridge/constants.py`.

## Quick Start
1. Create virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
2. Set your Perplexity API key:
   ```powershell
   $env:PERPLEXITY_API_KEY="your-key-here"
   ```
3. Run tests:
   ```powershell
   .venv\Scripts\pytest
   ```
