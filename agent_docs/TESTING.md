# ZoneSnap — Testing Strategy

## Unit Tests

Test files mirror the src/ structure:
- tests/core/ — zone geometry, layout validation
- tests/platform/ — Win32 API wrapper (mocked)
- tests/persistence/ — config file I/O

### What to Test
- **Zone hit-testing:** cursor inside zone, on border, outside all zones, at screen edges
- **Overlap detection:** two zones overlapping, adjacent (touching but not overlapping), fully contained
- **Boundary validation:** zone outside screen bounds, negative coordinates, zero-size zones
- **Config parsing:** valid JSON, malformed JSON, missing required fields, extra unknown fields
- **Layout validation:** empty layout, duplicate zone names, zones exceeding screen dimensions
- **Default fallback:** missing config file → create with defaults, corrupted file → reset to defaults

### What NOT to Unit Test
- UI rendering (overlay appearance, zone editor visuals) — manual test only
- System tray behaviour — manual test only
- Actual Win32 window movement — integration test / manual test only
- PySide6 widget interactions — manual test only

## Running Tests
```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=src --cov-report=term-missing

# Single test file
pytest tests/core/test_geometry.py -v
```

## Manual Test Checklist

Run through this before each release / after each phase:

### Overlay
- [ ] Ctrl+Alt+Z shows overlay
- [ ] Ctrl+Alt+Z again hides overlay
- [ ] Escape hides overlay
- [ ] Overlay covers full screen (5120×1392 usable area)
- [ ] Zone labels are readable
- [ ] Zone borders are visible against dark and light backgrounds

### Snapping
- [ ] Shift+drag a window → zone highlights on hover
- [ ] Release in zone → window snaps to zone bounds (check ±2px)
- [ ] Normal drag (no Shift) → no snapping, no interference
- [ ] Snap a small window (e.g. Calculator)
- [ ] Snap a large window (e.g. Chrome maximised then restored)
- [ ] Snap the same window to a different zone (should move cleanly)
- [ ] Snapped window stays in position after overlay dismissed

### Zone Editor
- [ ] Draw a new zone by clicking and dragging on canvas
- [ ] Resize an existing zone by dragging its handles
- [ ] Delete a zone
- [ ] Save layout → close editor → reopen → zones are preserved
- [ ] Cannot create overlapping zones (should prevent or warn)

### Layouts
- [ ] Save a layout with a custom name
- [ ] Switch between saved layouts
- [ ] Rename a layout
- [ ] Delete a layout
- [ ] Layouts persist after app restart

### System Tray
- [ ] Icon appears in system tray
- [ ] Left-click toggles overlay
- [ ] Right-click shows context menu
- [ ] Menu items work: toggle overlay, switch layout, open editor, settings, quit
- [ ] Quit fully exits the process (check Task Manager)

### Edge Cases
- [ ] Minimised window: skip or restore before snapping
- [ ] Maximised window: restore then snap
- [ ] App with min-size constraint (e.g. Spotify): snaps to closest valid size
- [ ] Second instance of ZoneSnap: shows message and exits
