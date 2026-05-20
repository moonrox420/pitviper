"""
pitviper.ui.main_window
~~~~~~~~~~~~~~~~~~~~~~~
Main application window with:
- Menu bar (File, Edit, View, Code, Terminal, Help)
- Toolbar with common actions
- Central code editor
- Dockable panels (File Explorer, Terminal, Problems, Git)
- Status bar with cursor position
"""

from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QIcon
from PySide6.QtWidgets import (
    QDockWidget,
    QFileDialog,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from pitviper.core.models import Project, ProjectSettings
from pitviper.data.git.repository import GitRepository
from pitviper.ui.editor.code_editor import CodeEditor
from pitviper.ui.panels.file_explorer import FileExplorer
from pitviper.ui.panels.git_panel import GitPanel
from pitviper.ui.panels.output_panel import OutputPanel
from pitviper.ui.panels.terminal_panel import TerminalPanel

log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    """Main PitViper IDE window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("PitViper IDE")
        self.setSize(QSize(1600, 1000))

        self._project: Project | None = None
        self._git: GitRepository | None = None

        self._setup_ui()
        self._setup_menu_bar()
        self._setup_toolbar()
        self._setup_status_bar()
        self._connect_signals()

    # ------------------------------------------------------------------
    # UI Setup
    # ------------------------------------------------------------------

    def _setup_ui(self) -> None:
        # Central widget: code editor
        self._editor = CodeEditor()

        central_layout = QVBoxLayout()
        central_layout.setContentsMargins(0, 0, 0, 0)
        central_layout.addWidget(self._editor)

        central_widget = QWidget()
        central_widget.setLayout(central_layout)
        self.setCentralWidget(central_widget)

        # Left panel: File Explorer
        self._file_explorer = FileExplorer()
        explorer_dock = QDockWidget("Explorer", self)
        explorer_dock.setWidget(self._file_explorer)
        explorer_dock.setObjectName("ExplorerDock")
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, explorer_dock)

        # Bottom panel: Terminal
        self._terminal = TerminalPanel()
        terminal_dock = QDockWidget("Terminal", self)
        terminal_dock.setWidget(self._terminal)
        terminal_dock.setObjectName("TerminalDock")
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, terminal_dock)

        # Bottom panel: Problems/Output
        self._output = OutputPanel()
        output_dock = QDockWidget("Problems", self)
        output_dock.setWidget(self._output)
        output_dock.setObjectName("OutputDock")
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, output_dock)
        self.tabifyDockWidget(terminal_dock, output_dock)
        terminal_dock.raise_()

        # Right panel: Git Status
        self._git_panel = GitPanel()
        git_dock = QDockWidget("Git", self)
        git_dock.setWidget(self._git_panel)
        git_dock.setObjectName("GitDock")
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, git_dock)

        # Restore previous layout
        self.restoreGeometry(self._load_window_geometry())

    def _setup_menu_bar(self) -> None:
        menubar = self.menuBar()

        # File menu
        file_menu = menubar.addMenu("&File")
        file_menu.addAction("&New Project").triggered.connect(self._new_project)
        file_menu.addAction("&Open Project").triggered.connect(self._open_project)
        file_menu.addSeparator()
        file_menu.addAction("&New File").triggered.connect(self._new_file)
        file_menu.addAction("&Open File").triggered.connect(self._open_file)
        file_menu.addAction("&Save").triggered.connect(self._save_file)
        file_menu.addAction("Save &All").triggered.connect(self._save_all)
        file_menu.addSeparator()
        file_menu.addAction("E&xit").triggered.connect(self.close)

        # Edit menu
        edit_menu = menubar.addMenu("&Edit")
        edit_menu.addAction("&Undo").triggered.connect(self._editor.undo)
        edit_menu.addAction("&Redo").triggered.connect(self._editor.redo)
        edit_menu.addSeparator()
        edit_menu.addAction("Cu&t").triggered.connect(self._editor.cut)
        edit_menu.addAction("&Copy").triggered.connect(self._editor.copy)
        edit_menu.addAction("&Paste").triggered.connect(self._editor.paste)

        # View menu
        view_menu = menubar.addMenu("&View")
        view_menu.addAction("Toggle &Explorer").triggered.connect(
            lambda: self.findChild(QDockWidget, "ExplorerDock").toggleViewAction().trigger()
        )
        view_menu.addAction("Toggle &Terminal").triggered.connect(
            lambda: self.findChild(QDockWidget, "TerminalDock").toggleViewAction().trigger()
        )
        view_menu.addSeparator()
        view_menu.addAction("Command Palette").triggered.connect(self._command_palette)

        # Help menu
        help_menu = menubar.addMenu("&Help")
        help_menu.addAction("&About").triggered.connect(self._show_about)

    def _setup_toolbar(self) -> None:
        toolbar = QToolBar("Main Toolbar")
        toolbar.setObjectName("MainToolbar")
        self.addToolBar(toolbar)

        toolbar.addAction("New File").triggered.connect(self._new_file)
        toolbar.addAction("Open File").triggered.connect(self._open_file)
        toolbar.addAction("Save").triggered.connect(self._save_file)
        toolbar.addSeparator()
        toolbar.addAction("Run").triggered.connect(self._run_file)
        toolbar.addAction("Debug").triggered.connect(self._debug_file)

    def _setup_status_bar(self) -> None:
        self.statusBar().showMessage("Ready")
        self._editor.cursorMoved.connect(self._on_cursor_moved)

    # ------------------------------------------------------------------
    # Signal handlers
    # ------------------------------------------------------------------

    def _connect_signals(self) -> None:
        self._file_explorer.fileOpenRequested.connect(self._open_file_path)
        self._editor.saveRequested.connect(self._save_file)

    def _on_cursor_moved(self, line: int, column: int) -> None:
        self.statusBar().showMessage(f"Line {line}, Column {column}")

    # ------------------------------------------------------------------
    # File operations
    # ------------------------------------------------------------------

    def _new_project(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Select Project Root")
        if path:
            self._open_project_path(Path(path))

    def _open_project(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Open Project")
        if path:
            self._open_project_path(Path(path))

    def _open_project_path(self, path: Path) -> None:
        self._project = Project(root=path, name=path.name)
        self._git = GitRepository(path)
        self._file_explorer.set_root(path)
        self._terminal.set_cwd(path)
        self._git_panel.set_repository(self._git)
        self.setWindowTitle(f"PitViper — {path.name}")
        log.info("Opened project: %s", path)

    def _new_file(self) -> None:
        self._editor.setPlainText("")
        self._editor._path = None

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open File")
        if path:
            self._open_file_path(Path(path))

    def _open_file_path(self, path: Path) -> None:
        if self._editor.load_file(path):
            self._file_explorer.select_file(path)
            self.setWindowTitle(f"PitViper — {path.name}")

    def _save_file(self) -> None:
        if self._editor._path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Save File")
            if path:
                self._editor.save_file(Path(path))
        else:
            self._editor.save_file()

    def _save_all(self) -> None:
        self._save_file()

    # ------------------------------------------------------------------
    # Execution
    # ------------------------------------------------------------------

    def _run_file(self) -> None:
        if self._editor._path:
            cmd = f"python {self._editor._path.name}\n"
            self._terminal.send_to_active(cmd)

    def _debug_file(self) -> None:
        QMessageBox.information(
            self, "Debug", "Debugger coming in M2 (with debugpy integration)"
        )

    # ------------------------------------------------------------------
    # UI Actions
    # ------------------------------------------------------------------

    def _command_palette(self) -> None:
        QMessageBox.information(
            self, "Command Palette", "Press Ctrl+Shift+P for commands"
        )

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            "About PitViper",
            "PitViper IDE v1.0\n\n"
            "The Pure-Python IDE That Plays No Games.\n"
            "https://pitviper.dev",
        )

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _load_window_geometry(self) -> bytes:
        from pitviper.core.settings import get_settings
        settings = get_settings()
        return settings.get("session.window_geometry", b"")

    def closeEvent(self, event) -> None:
        from pitviper.core.settings import get_settings
        settings = get_settings()
        settings.set("session.window_geometry", self.saveGeometry())
        super().closeEvent(event)
