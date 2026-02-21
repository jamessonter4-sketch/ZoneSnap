"""Settings panel for ZoneSnap.

A dialog window for configuring user preferences:
- Global hotkey binding
- Zone gap size (0-8px)
- Snap modifier key

Changes are saved to config.json on accept.
"""

from __future__ import annotations

import logging
from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from src.core.models import Config
from src.platform.hotkeys import parse_hotkey_string

log = logging.getLogger(__name__)


class SettingsPanel(QDialog):
    """Settings dialog for user preferences."""

    def __init__(
        self,
        config: Config,
        on_save: Callable[[Config], None],
        parent: QWidget | None = None,
    ) -> None:
        """Initialise the settings panel with current config.

        Args:
            config: Current configuration to populate the form.
            on_save: Callback invoked with updated Config when user saves.
            parent: Parent widget.
        """
        super().__init__(parent)
        self._config = config
        self._on_save = on_save

        self.setWindowTitle("ZoneSnap — Settings")
        self.setMinimumWidth(400)

        # Hotkey input
        self._hotkey_input = QLineEdit(config.hotkey)
        self._hotkey_input.setPlaceholderText("e.g. Ctrl+Alt+Z")

        # Gap size spinner
        self._gap_spin = QSpinBox()
        self._gap_spin.setRange(0, 8)
        self._gap_spin.setValue(config.gap_px)
        self._gap_spin.setSuffix(" px")

        # Snap modifier combo
        self._modifier_combo = QComboBox()
        self._modifier_combo.addItems(["Shift", "Ctrl", "Alt"])
        idx = self._modifier_combo.findText(config.snap_modifier, Qt.MatchFlag.MatchFixedString)
        if idx >= 0:
            self._modifier_combo.setCurrentIndex(idx)

        # Form layout
        form = QFormLayout()
        form.addRow("Global hotkey:", self._hotkey_input)
        form.addRow("Zone gap:", self._gap_spin)
        form.addRow("Snap modifier:", self._modifier_combo)

        # Buttons
        self._btn_save = QPushButton("Save")
        self._btn_save.clicked.connect(self._save)
        self._btn_cancel = QPushButton("Cancel")
        self._btn_cancel.clicked.connect(self.reject)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        btn_row.addWidget(self._btn_save)
        btn_row.addWidget(self._btn_cancel)

        main_layout = QVBoxLayout(self)
        main_layout.addLayout(form)
        main_layout.addLayout(btn_row)

        # Dark theme
        self.setStyleSheet(
            "QDialog { background: #1e1e2a; color: #c8c8dc; }"
            "QLabel { color: #c8c8dc; }"
            "QLineEdit, QSpinBox, QComboBox { background: #2a2a3e; color: #c8c8dc; "
            "border: 1px solid #555; padding: 4px; }"
            "QPushButton { background: #2a2a3e; color: #c8c8dc; border: 1px solid #555; "
            "padding: 6px 14px; border-radius: 3px; }"
            "QPushButton:hover { background: #3a3a55; }"
            "QComboBox QAbstractItemView { background: #2a2a3e; color: #c8c8dc; "
            "selection-background-color: #4a4a6e; }"
        )

    def _save(self) -> None:
        """Validate inputs and save config."""
        hotkey = self._hotkey_input.text().strip()
        if not hotkey:
            QMessageBox.warning(self, "Invalid Hotkey", "Hotkey cannot be empty.")
            return

        try:
            parse_hotkey_string(hotkey)
        except ValueError as e:
            QMessageBox.warning(self, "Invalid Hotkey", str(e))
            return

        new_config = Config(
            hotkey=hotkey,
            gap_px=self._gap_spin.value(),
            active_layout=self._config.active_layout,
            snap_modifier=self._modifier_combo.currentText(),
        )
        self._on_save(new_config)
        self.accept()

    def get_config(self) -> Config:
        """Return a Config reflecting the current form values.

        Returns:
            Config instance with values from the UI fields.
        """
        return Config(
            hotkey=self._hotkey_input.text().strip() or self._config.hotkey,
            gap_px=self._gap_spin.value(),
            active_layout=self._config.active_layout,
            snap_modifier=self._modifier_combo.currentText(),
        )
