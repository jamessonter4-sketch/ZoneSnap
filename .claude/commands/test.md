---
description: Run tests with coverage
allowed-tools: Bash(*)
---

1. Run `pytest tests/ -v --cov=src --cov-report=term-missing`
2. Show any failures with full context
3. Show coverage summary
4. Flag any src/ modules with 0% coverage
