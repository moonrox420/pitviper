"""
pitviper.app.application
~~~~~~~~~~~~~~~~~~~~~~~~
Application lifecycle manager and dependency injection.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from pitviper.core.settings import init_settings
from pitviper.ui.main_window import MainWindow
from pitviper.ui.themes.dark_theme import apply_dark_theme

log = logging.getLogger(__name__)


class PitViperApplication(QApplication):
    """
    Main application class.

    Handles:
    - Settings initialization
    - Theme loading
    - Main window creation
    - Application lifecycle
    """

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)

        self.setApplicationName("PitViper")
        self.setApplicationVersion("1.0.0")
        self.setApplicationDisplayName("PitViper IDE")
        self.setOrganizationName("PitViper Project")

        self._config_dir = self._init_config_dir()
        self._settings = init_settings(self._config_dir / "settings.toml")

        apply_dark_theme(self)

        self._main_window = MainWindow()
        self._main_window.show()

    # ------------------------------------------------------------------

    def _init_config_dir(self) -> Path:
        """Initialize and return the config directory path."""
        if sys.platform == "win32":
            base = Path.home() / "AppData" / "Roaming"
        elif sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support"
        else:
            base = Path.home() / ".config"

        config_dir = base / "pitviper"
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir

    @property
    def config_dir(self) -> Path:
        return self._config_dir

    @property
    def settings(self):
        from pitviper.core.settings import get_settings
        return get_settings()

    @property
    def main_window(self) -> MainWindow:
        return self._main_window
