"""
AppViewModel - Main application state and commands (M1).
Minimal implementation to make main.py runnable.
"""

from pathlib import Path
from typing import Callable, Optional


class AppViewModel:
    """Main application ViewModel."""

    def __init__(self) -> None:
        self._status_callback: Optional[Callable[[str], None]] = None
        self.current_project: Optional[Path] = None

    def startup(self) -> None:
        if self._status_callback:
            self._status_callback("PitViper started - Zero telemetry mode")

    def shutdown(self) -> None:
        pass

    def open_project(self, path: Path) -> bool:
        self.current_project = path
        if self._status_callback:
            self._status_callback(f"Project opened: {path}")
        return True

    def set_theme(self, theme: str) -> None:
        if self._status_callback:
            self._status_callback(f"Theme changed to: {theme}")

    def on_status_changed(self, callback: Callable[[str], None]) -> None:
        self._status_callback = callback