from pathlib import Path
from typing import Any
import sys

from PySide6.QtCore import QSize, Qt

from PySide6.QtGui import QAction

from PySide6.QtWidgets import (
    QApplication,
    QDockWidget,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
)

from pitviper.data.settings import SettingsRepository
from pitviper.ui.editor import CodeEditor
from pitviper.ui.file_tree import FileTreeWidget
from pitviper.ui.outline import SymbolOutlineWidget
from pitviper.ui.terminal import TerminalWidget
from pitviper.viewmodels.app import AppViewModel

"""
Main application entry point - M1 implementation.
Real editor with syntax highlighting, file tree, and project management.
"""


class PITViperMainWindow(QMainWindow):
    """
    Main PitViper IDE window.
    Includes editor, project tree, symbol outline, and terminal.
    """

    def __init__(self) -> None:
        super().__init__()
        self.app_vm = AppViewModel()
        self.settings_repo = SettingsRepository()

        assert (
            self.settings_repo.get("security.telemetry_enabled") is False
        ), "Telemetry must be disabled"

        self.setWindowTitle("PitViper IDE - Local. Private. Unlimited.")
        self.setMinimumSize(QSize(1400, 900))

        self._setup_ui()
        self._setup_menus()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Setup IDE interface."""
        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.file_tree = FileTreeWidget()
        splitter.addWidget(self.file_tree)

        self.editor = CodeEditor()
        splitter.addWidget(self.editor)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setSizes([300, 1100])
        self.setCentralWidget(splitter)

        self.outline = SymbolOutlineWidget()
        outline_dock = QDockWidget("Outline")
        outline_dock.setWidget(self.outline)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, outline_dock)

        self.terminal = TerminalWidget()
        terminal_dock = QDockWidget("Terminal")
        terminal_dock.setWidget(self.terminal)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, terminal_dock)

        self.status_label = QLabel("Ready | No project open")
        self.statusBar().addWidget(self.status_label, 1)

    def _setup_menus(self) -> None:
        """Setup menu bar."""
        menubar = self.menuBar()

        file_menu = menubar.addMenu("&File")

        open_project_action = QAction("&Open Project", self)
        open_project_action.setShortcut("Ctrl+K Ctrl+O")
        open_project_action.triggered.connect(self.on_open_project)
        file_menu.addAction(open_project_action)

        file_menu.addSeparator()

        save_action = QAction("&Save", self)
        save_action.setShortcut("Ctrl+S")
        save_action.triggered.connect(self.on_save_file)
        file_menu.addAction(save_action)

        file_menu.addSeparator()

        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        view_menu = menubar.addMenu("&View")
        theme_action = QAction("&Toggle Dark/Light Theme", self)
        theme_action.setShortcut("Ctrl+Shift+T")
        theme_action.triggered.connect(self.on_toggle_theme)
        view_menu.addAction(theme_action)

        help_menu = menubar.addMenu("&Help")
        about_action = QAction("&About", self)
        about_action.triggered.connect(self.on_about)
        help_menu.addAction(about_action)

    def _connect_signals(self) -> None:
        """Connect widget and viewmodel signals."""
        self.file_tree.file_double_clicked.connect(self.on_file_open)
        self.app_vm.on_status_changed(self.on_status_message)
        self.outline.symbol_clicked.connect(self.on_symbol_clicked)
        self.editor.modificationChanged.connect(self.on_editor_modified)

    def on_open_project(self) -> None:
        """Open a project folder."""
        project_path = QFileDialog.getExistingDirectory(
            self, "Open Project", str(Path.home())
        )
        if project_path:
            project_root = Path(project_path)
            success = self.app_vm.open_project(project_root)
            if success:
                self.file_tree.load_project(project_root)
                self.terminal.set_working_dir(project_root)
                self.status_label.setText(f"Project: {project_path}")

    def on_file_open(self, file_path: Path) -> None:
        """Open a file in editor."""
        success = self.editor.open_file(file_path)
        if success:
            self.status_label.setText(f"Opened: {file_path.name}")
            self.outline.update_symbols(file_path)
            self.terminal.set_working_dir(file_path.parent)
        else:
            QMessageBox.warning(self, "Error", f"Could not open {file_path}")

    def on_symbol_clicked(self, line: int) -> None:
        """Jump to symbol in editor."""
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.MoveOperation.Start)
        for _ in range(line - 1):
            cursor.movePosition(cursor.MoveOperation.Down)
        self.editor.setTextCursor(cursor)
        self.editor.ensureCursorVisible()

    def on_editor_modified(self) -> None:
        """Track editor modifications."""
        if self.editor.is_modified and self.editor.current_file:
            title = f"PitViper IDE - {self.editor.current_file.name} *"
            self.setWindowTitle(title)

    def on_save_file(self) -> None:
        """Save current file."""
        if self.editor.current_file:
            success = self.editor.save_file()
            if success:
                self.status_label.setText(f"Saved: {self.editor.current_file.name}")
                self.setWindowTitle("PitViper IDE - Local. Private. Unlimited.")
            else:
                QMessageBox.warning(self, "Error", "Could not save file")

    def on_toggle_theme(self) -> None:
        """Toggle theme."""
        current = self.settings_repo.get("theme", "dark")
        new_theme = "light" if current == "dark" else "dark"
        self.app_vm.set_theme(new_theme)
        self.status_label.setText(f"Theme: {new_theme}")

    def on_status_message(self, message: str) -> None:
        """Update status from ViewModel."""
        self.status_label.setText(message)

    def on_about(self) -> None:
        """Show about dialog."""
        QMessageBox.information(
            self,
            "About PitViper",
            "PitViper IDE v0.1.0\n\n"
            "The Pure-Python IDE That Plays No Games.\n\n"
            "100% Local - Zero Cloud - Zero Telemetry - No Limits\n\n"
            "M1 Foundation - Features:\n"
            "- Python syntax highlighting (FR-002)\n"
            "- Code editor with line numbers (FR-001, FR-004)\n"
            "- Project explorer (FR-084)\n"
            "- File management (FR-087)\n"
            "- ZERO telemetry guarantee\n"
            "- Unlimited file size support (FR-021)",
        )

    def closeEvent(self, event: Any) -> None:  # noqa: N802
        """Handle window close."""
        self.app_vm.shutdown()
        event.accept()


def main() -> int:
    """Main entry point."""
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = PITViperMainWindow()
    window.app_vm.startup()
    window.show()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())