"""Tests for src/persistence/config_store.py."""

from __future__ import annotations

import json
from pathlib import Path

from src.core.models import Config
from src.persistence.config_store import (
    CONFIG_FILENAME,
    get_config_path,
    load_config,
    save_config,
)


class TestGetConfigPath:
    def test_creates_directory(self, tmp_path: Path) -> None:
        subdir = tmp_path / "nested" / "dir"
        path = get_config_path(subdir)
        assert subdir.is_dir()
        assert path == subdir / CONFIG_FILENAME

    def test_existing_directory(self, tmp_path: Path) -> None:
        path = get_config_path(tmp_path)
        assert path == tmp_path / CONFIG_FILENAME


class TestLoadConfig:
    def test_missing_file_returns_defaults(self, tmp_path: Path) -> None:
        config = load_config(tmp_path)
        assert config == Config()

    def test_valid_full_config(self, tmp_path: Path) -> None:
        data = {
            "hotkey": "Ctrl+Shift+Z",
            "gap_px": 4,
            "active_layout": "Work",
            "snap_modifier": "Alt",
        }
        (tmp_path / CONFIG_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        config = load_config(tmp_path)
        assert config.hotkey == "Ctrl+Shift+Z"
        assert config.gap_px == 4
        assert config.active_layout == "Work"
        assert config.snap_modifier == "Alt"

    def test_missing_fields_filled_with_defaults(self, tmp_path: Path) -> None:
        data = {"hotkey": "F12"}
        (tmp_path / CONFIG_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        config = load_config(tmp_path)
        assert config.hotkey == "F12"
        assert config.gap_px == 0  # default
        assert config.active_layout == "Default"  # default
        assert config.snap_modifier == "Shift"  # default

    def test_extra_fields_ignored(self, tmp_path: Path) -> None:
        data = {"hotkey": "Ctrl+Alt+Z", "unknown_field": True, "version": 99}
        (tmp_path / CONFIG_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        config = load_config(tmp_path)
        assert config == Config()

    def test_malformed_json_returns_defaults(self, tmp_path: Path) -> None:
        (tmp_path / CONFIG_FILENAME).write_text("{bad json!", encoding="utf-8")
        config = load_config(tmp_path)
        assert config == Config()

    def test_wrong_type_for_field_uses_default(self, tmp_path: Path) -> None:
        data = {"hotkey": 123, "gap_px": "not a number"}
        (tmp_path / CONFIG_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        config = load_config(tmp_path)
        assert config.hotkey == "Ctrl+Alt+Z"  # default, because 123 is not str
        assert config.gap_px == 0  # default, because "not a number" is not int

    def test_json_array_root_returns_defaults(self, tmp_path: Path) -> None:
        (tmp_path / CONFIG_FILENAME).write_text("[1, 2, 3]", encoding="utf-8")
        config = load_config(tmp_path)
        assert config == Config()

    def test_empty_object_returns_defaults(self, tmp_path: Path) -> None:
        (tmp_path / CONFIG_FILENAME).write_text("{}", encoding="utf-8")
        config = load_config(tmp_path)
        assert config == Config()


class TestSaveConfig:
    def test_save_creates_file(self, tmp_path: Path) -> None:
        config = Config()
        save_config(config, tmp_path)
        path = tmp_path / CONFIG_FILENAME
        assert path.exists()
        data = json.loads(path.read_text(encoding="utf-8"))
        assert data["hotkey"] == "Ctrl+Alt+Z"
        assert data["gap_px"] == 0

    def test_save_creates_directory(self, tmp_path: Path) -> None:
        subdir = tmp_path / "new" / "dir"
        save_config(Config(), subdir)
        assert (subdir / CONFIG_FILENAME).exists()

    def test_save_custom_values(self, tmp_path: Path) -> None:
        config = Config(hotkey="F5", gap_px=8, active_layout="Gaming")
        save_config(config, tmp_path)
        data = json.loads((tmp_path / CONFIG_FILENAME).read_text(encoding="utf-8"))
        assert data["hotkey"] == "F5"
        assert data["gap_px"] == 8
        assert data["active_layout"] == "Gaming"

    def test_save_overwrites_existing(self, tmp_path: Path) -> None:
        save_config(Config(hotkey="First"), tmp_path)
        save_config(Config(hotkey="Second"), tmp_path)
        data = json.loads((tmp_path / CONFIG_FILENAME).read_text(encoding="utf-8"))
        assert data["hotkey"] == "Second"

    def test_roundtrip(self, tmp_path: Path) -> None:
        original = Config(hotkey="Ctrl+F1", gap_px=6, active_layout="Dev", snap_modifier="Ctrl")
        save_config(original, tmp_path)
        loaded = load_config(tmp_path)
        assert loaded == original

    def test_human_readable_format(self, tmp_path: Path) -> None:
        save_config(Config(), tmp_path)
        raw = (tmp_path / CONFIG_FILENAME).read_text(encoding="utf-8")
        assert "\n" in raw  # indented, not single-line
        assert raw.endswith("\n")  # trailing newline


class TestShowWelcome:
    def test_default_is_true(self, tmp_path: Path) -> None:
        config = load_config(tmp_path)
        assert config.show_welcome is True

    def test_roundtrip_false(self, tmp_path: Path) -> None:
        config = Config(show_welcome=False)
        save_config(config, tmp_path)
        loaded = load_config(tmp_path)
        assert loaded.show_welcome is False

    def test_roundtrip_true(self, tmp_path: Path) -> None:
        config = Config(show_welcome=True)
        save_config(config, tmp_path)
        loaded = load_config(tmp_path)
        assert loaded.show_welcome is True

    def test_missing_field_defaults_true(self, tmp_path: Path) -> None:
        """Backwards-compatible: old config without show_welcome gets True."""
        data = {"hotkey": "Ctrl+Alt+Z", "gap_px": 0}
        (tmp_path / CONFIG_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        config = load_config(tmp_path)
        assert config.show_welcome is True

    def test_wrong_type_uses_default(self, tmp_path: Path) -> None:
        data = {"show_welcome": "yes"}
        (tmp_path / CONFIG_FILENAME).write_text(json.dumps(data), encoding="utf-8")
        config = load_config(tmp_path)
        assert config.show_welcome is True
