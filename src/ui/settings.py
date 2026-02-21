"""Settings panel for ZoneSnap.

A dialog window for configuring user preferences:
- Global hotkey binding
- Zone gap size (0-8px)
- Snap modifier key
- Active layout selection

Changes are applied immediately and persisted to config.json.
"""

from __future__ import annotations

from collections.abc import Callable

from src.core.models import Config


class SettingsPanel:
    """Settings dialog for user preferences.

    This will be a PySide6 QDialog subclass in implementation.
    """

    def __init__(
        self,
        config: Config,
        on_save: Callable[[Config], None],
    ) -> None:
        """Initialise the settings panel with current config.

        Args:
            config: Current configuration to populate the form.
            on_save: Callback invoked with updated Config when user saves.
        """
        ...

    def get_config(self) -> Config:
        """Return a Config reflecting the current form values.

        Returns:
            Config instance with values from the UI fields.
        """
        ...
