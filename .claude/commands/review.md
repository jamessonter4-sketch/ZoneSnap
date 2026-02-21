---
description: Review recent changes against project conventions
allowed-tools: Read, Bash(git:*, ruff:*, mypy:*)
---

1. Read @agent_docs/CONVENTIONS.md for established patterns
2. Run `git diff` to see uncommitted changes
3. Run `ruff check src/ tests/` for lint issues
4. Run `mypy src/` for type issues
5. Check changes follow the patterns in CONVENTIONS.md
6. Report any deviations or concerns
