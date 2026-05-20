"""
Project explorer file tree widget (FR-084, FR-091).
Shows project files in a hierarchical tree view.
No file count or size limits.
"""

from pathlib import Path

from PySide6.QtCore import QFileSystemWatcher, Qt, Signal
from PySide6.QtWidgets import (
    QLineEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)


class FileTreeWidget(QWidget):
    """File tree for project exploration."""

    file_selected = Signal(Path)
    file_double_clicked = Signal(Path)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.root_path: Path | None = None
        self.watcher = QFileSystemWatcher()
        self.watcher.fileChanged.connect(self.on_file_changed)
        self.watcher.directoryChanged.connect(self.on_directory_changed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Search box
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search files... (Ctrl+P)")
        layout.addWidget(self.search_box)

        # Tree widget
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Name"])
        self.tree.itemClicked.connect(self.on_item_clicked)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        layout.addWidget(self.tree)

    def load_project(self, root_path: Path) -> None:
        """Load project tree (FR-084)."""
        self.root_path = root_path
        self.tree.clear()

        root_item = QTreeWidgetItem([root_path.name])
        root_item.setData(0, Qt.UserRole, str(root_path))
        self.tree.addTopLevelItem(root_item)

        self._load_directory(root_item, root_path)
        root_item.setExpanded(True)

    def _load_directory(
        self, parent_item: QTreeWidgetItem, directory: Path, depth: int = 0
    ) -> None:
        """Recursively load directory contents (FR-090: no file count limit)."""
        if depth > 20:  # Prevent infinite recursion
            return

        try:
            items = sorted(directory.iterdir())
        except (PermissionError, OSError):
            return

        # Directories first, then files
        dirs = [
            item for item in items if item.is_dir() and not item.name.startswith(".")
        ]
        files = [
            item for item in items if item.is_file() and not item.name.startswith(".")
        ]

        for dir_path in dirs:
            try:
                dir_item = QTreeWidgetItem([dir_path.name])
                dir_item.setData(0, Qt.UserRole, str(dir_path))
                parent_item.addChild(dir_item)
                self._load_directory(dir_item, dir_path, depth + 1)
                self.watcher.addPath(str(dir_path))
            except Exception:
                pass

        for file_path in files:
            try:
                file_item = QTreeWidgetItem([file_path.name])
                file_item.setData(0, Qt.UserRole, str(file_path))
                parent_item.addChild(file_item)
                self.watcher.addPath(str(file_path))
            except Exception:
                pass

    def on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Handle item click."""
        path_str = item.data(0, Qt.UserRole)
        if path_str:
            path = Path(path_str)
            if path.is_file():
                self.file_selected.emit(path)

    def on_item_double_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Handle item double-click."""
        path_str = item.data(0, Qt.UserRole)
        if path_str:
            path = Path(path_str)
            if path.is_file():
                self.file_double_clicked.emit(path)

    def on_file_changed(self, path: str) -> None:
        """Handle file change (FR-084: monitoring)."""
        changed_path = Path(path)
        if changed_path.is_file():
            self.file_selected.emit(changed_path)

    def on_directory_changed(self, path: str) -> None:
        """Handle directory change."""
        # Reload tree on changes
        if self.root_path:
            self.load_project(self.root_path)
