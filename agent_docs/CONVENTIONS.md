# ZoneSnap — Code Conventions

Extracted from Phase 1 code. These are examples, not rules — follow the patterns you see in the codebase.

## Naming

- **Modules:** `snake_case.py` — one concern per file (e.g. `config_store.py`, `window_manager.py`)
- **Functions:** `snake_case` — verb-first for actions (`move_window`, `load_config`), noun for queries (`get_work_area`, `hit_test`)
- **Private helpers:** `_leading_underscore` — internal to the module, not part of the public API (`_parse_zone`, `_is_maximised`, `_str_field`)
- **Constants:** `UPPER_SNAKE_CASE` at module level (`HOTKEY_OVERLAY_TOGGLE`, `CONFIG_FILENAME`, `DWMWA_EXTENDED_FRAME_BOUNDS`)
- **Dataclasses:** `PascalCase` (`Rect`, `Zone`, `Layout`, `Config`, `WindowInfo`)

## Typing

All functions have full type annotations. Use `from __future__ import annotations` at the top of every module.

- Return `X | None` rather than `Optional[X]`
- Use `list[X]` / `dict[K, V]` / `tuple[X, Y]` (lowercase generics, not `List`/`Dict`/`Tuple`)
- Frozen dataclasses for value types (`Rect`); mutable for entities (`Zone`, `Layout`, `Config`)

**Authoritative example — pure function with union return:**
`src/core/geometry.py:17` — `hit_test` shows typed params, `Zone | None` return, and docstring with Args/Returns.

**Authoritative example — dataclass with validation:**
`src/core/models.py:17` — `Rect` shows `frozen=True`, `__post_init__` validation raising `ValueError`, and computed `@property` accessors.

## Error Handling

Two patterns depending on the layer:

### 1. Core layer: raise on invalid input
`src/core/models.py:30` — `Rect.__post_init__` raises `ValueError` for non-positive dimensions. Callers are expected to provide valid data.

### 2. Persistence layer: degrade gracefully, never crash
`src/persistence/config_store.py:52` — `load_config` shows the pattern:
- Missing file → return defaults
- Malformed JSON → log warning, return defaults
- Wrong field types → use per-field default
- Extra/unknown fields → ignore silently

Private helpers `_str_field` (`config_store.py:27`) and `_int_field` (`config_store.py:33`) extract typed values with fallback defaults — no exceptions leak.

### 3. Platform layer: catch broadly, return safe fallback
`src/platform/window_manager.py:144` — `get_extended_frame_bounds` tries the DWM call, falls back to `get_window_rect()` on failure.
`src/platform/window_manager.py:174` — `move_window` logs a debug message when a window has min-size constraints but does not raise or retry.

## Docstrings

Google-style with `Args:` and `Returns:` sections. One-line summary, blank line, then detail. Only on public functions — private helpers get a one-liner.

**Authoritative example:** `src/core/geometry.py:84` — `validate_layout` shows the full pattern: summary, detailed description of checks performed, Args, Returns.

## Test Structure

- Test files mirror `src/` structure: `tests/core/test_geometry.py` tests `src/core/geometry.py`
- Tests grouped in classes by function: `class TestHitTest`, `class TestLoadConfig`
- Method names: `test_<scenario>` — e.g. `test_missing_file_returns_defaults`
- Platform tests mock Win32 calls via `unittest.mock.patch`
- Persistence tests use `tmp_path` fixture for filesystem isolation

## What Ruff Handles (don't repeat here)

The following are enforced by `ruff check` and `ruff format` (see `pyproject.toml`):

- **Import sorting** (I001) — stdlib, third-party, local; alphabetical within groups
- **Line length** — max 100 characters
- **Unused imports/variables** (F401, F841)
- **Trailing whitespace, blank lines, indentation**
- **Modern Python syntax** (UP rules) — `X | Y` instead of `Union`, lowercase generics
- **Simplification** (SIM rules) — collapsible `if` statements, ternaries, etc.
- **Bugbear** (B rules) — `zip()` requires `strict=`, mutable default args, etc.

Don't manually enforce any of the above — just run `ruff check --fix` and `ruff format`.
