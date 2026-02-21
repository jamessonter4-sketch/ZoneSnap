"""Tests for per-app zone memory persistence."""

from __future__ import annotations

import json

from src.persistence.app_zone_store import AppZoneMemory


class TestAppZoneMemory:
    """Tests for AppZoneMemory."""

    def test_record_and_get(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        mem.record(r"C:\Apps\chrome.exe", "Default", "Left")
        assert mem.get_zone(r"C:\Apps\chrome.exe", "Default") == "Left"

    def test_case_insensitive_exe(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        mem.record(r"C:\Apps\Chrome.EXE", "Default", "Left")
        assert mem.get_zone(r"c:\apps\chrome.exe", "Default") == "Left"

    def test_get_missing_returns_none(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        assert mem.get_zone(r"C:\Apps\chrome.exe", "Default") is None

    def test_get_wrong_layout_returns_none(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        mem.record(r"C:\Apps\chrome.exe", "Default", "Left")
        assert mem.get_zone(r"C:\Apps\chrome.exe", "Other") is None

    def test_persists_to_disk(self, tmp_path):
        mem1 = AppZoneMemory(config_dir=tmp_path)
        mem1.record(r"C:\Apps\code.exe", "Deep Work", "Main")

        # Load from a fresh instance
        mem2 = AppZoneMemory(config_dir=tmp_path)
        assert mem2.get_zone(r"C:\Apps\code.exe", "Deep Work") == "Main"

    def test_get_all_for_layout(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        mem.record(r"C:\Apps\chrome.exe", "Default", "Left")
        mem.record(r"C:\Apps\code.exe", "Default", "Right")
        mem.record(r"C:\Apps\code.exe", "Other", "Main")

        result = mem.get_all_for_layout("Default")
        assert len(result) == 2
        assert result[r"c:\apps\chrome.exe"] == "Left"
        assert result[r"c:\apps\code.exe"] == "Right"

    def test_overwrite_existing_mapping(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        mem.record(r"C:\Apps\chrome.exe", "Default", "Left")
        mem.record(r"C:\Apps\chrome.exe", "Default", "Right")
        assert mem.get_zone(r"C:\Apps\chrome.exe", "Default") == "Right"

    def test_empty_file_loads_clean(self, tmp_path):
        (tmp_path / "app-zones.json").write_text("{}", encoding="utf-8")
        mem = AppZoneMemory(config_dir=tmp_path)
        assert mem.get_zone("anything", "any") is None

    def test_malformed_json_loads_clean(self, tmp_path):
        (tmp_path / "app-zones.json").write_text("not json", encoding="utf-8")
        mem = AppZoneMemory(config_dir=tmp_path)
        assert mem.get_zone("anything", "any") is None

    def test_json_structure(self, tmp_path):
        mem = AppZoneMemory(config_dir=tmp_path)
        mem.record(r"C:\Apps\test.exe", "Default", "Zone 1")

        data = json.loads((tmp_path / "app-zones.json").read_text(encoding="utf-8"))
        assert "mappings" in data
        assert r"c:\apps\test.exe" in data["mappings"]
        assert data["mappings"][r"c:\apps\test.exe"]["Default"] == "Zone 1"
