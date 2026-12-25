# Draft Bug Report: External CLI Output Format Mismatch (Gemini CLI / CLI Pool)

- Component: agent-bridge CLI adapters / Gemini CLI output parser
- Related references in repo:
  - C:\Users\anton\Projects\agent-bridge\.venv\Lib\site-packages\pip\_vendor\rich\_emoji_codes.py:107
  - C:\Users\anton\Projects\agent-bridge\docs\PLAN.md:16
  - C:\Users\anton\Projects\agent-bridge\docs\PLAN.md:30
  - C:\Users\anton\Projects\agent-bridge\docs\PLAN.md:32
  - C:\Users\anton\Projects\agent-bridge\docs\PLAN.md:36
  - C:\Users\anton\Projects\agent-bridge\docs\PLAN.md:48
  - C:\Users\anton\Projects\agent-bridge\docs\SPECIFICATION.md:9
  - C:\Users\anton\Projects\agent-bridge\docs\SPECIFICATION.md:18
  - C:\Users\anton\Projects\agent-bridge\docs\SPECIFICATION.md:23
  - C:\Users\anton\Projects\agent-bridge\docs\SPECIFICATION.md:61
- Issue: Non-JSON / ANSI-wrapped / streaming CLI output can break strict parsers or turn contracts.
- Expected: Clean structured JSON or documented --output-format schema with deterministic exit codes.
- Next action: Attach raw stdout/stderr sample from a failing Gemini CLI run before opening upstream issue.