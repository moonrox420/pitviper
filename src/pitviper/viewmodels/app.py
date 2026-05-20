from collections.abc import Callable
from pathlib import Path

from pitviper.data.settings import SettingsRepository

"""
Application ViewModel.
Coordinates project lifecycle state and user-visible status updates.
"""






class AppViewModel:
    """Presentation logic for app-level actions."""


    def __init__(self) -> None:
        self.settings_repo = SettingsRepository()
        self.current_project: Path | None = None
        self._status_callbacks: list[Callable[[str], None]] = []


    def on_status_changed(self, callback: Callable[[str], None]) -> None:
        """Register status listener."""
        self._status_callbacks.append(callback)


    def _emit_status(self, message: str) -> None:
        for callback in self._status_callbacks:
            callback(message)


    def startup(self) -> None:
        """Initialize app state."""
        self._emit_status("Ready | No project open")


    def shutdown(self) -> None:
        """Cleanup app state."""
        self._emit_status("Shutting down...")


    def open_project(self, project_path: Path) -> bool:
        """Open an existing project path."""
        if not project_path.exists() or not project_path.is_dir():
            self._emit_status(f"Invalid project path: {project_path}")
            return False

        self.current_project = project_path
        self._record_recent_project(project_path)
        self._emit_status(f"Project opened: {project_path}")
        return True


    def set_theme(self, theme: str) -> None:
        """Set active theme preference."""
        self.settings_repo.set("theme", theme)
        self._emit_status(f"Theme changed to: {theme}")


    def _record_recent_project(self, project_path: Path) -> None:
        """Persist project in recent history."""
        recent = self.settings_repo.get("workspace.recent_projects", [])
        if not isinstance(recent, list):
            recent = []

        project_str = str(project_path)
        if project_str in recent:
            recent.remove(project_str)
        recent.insert(0, project_str)

        self.settings_repo.set("workspace.recent_projects", recent[:20])
        self.settings_repo.set("workspace.last_open_project", project_str)
