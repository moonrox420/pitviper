"""
pitviper.ui.panels.file_explorer
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
File explorer panel with:
- QFileSystemModel with git status decoration
- Context menu (new file/folder, rename, delete, copy path)
- File watching via QFileSystemWatcher
- .gitignore-aware filtering toggle
- Double-click to open file
"""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    QDir,
    QFileInfo,
    QModelIndex,
    QSortFilterProxyModel,
    Qt,
    Signal,
)
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileSystemModel,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QToolButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from pitviper.core.models import FileStatus


# ---------------------------------------------------------------------------
# Git-aware proxy model
# ---------------------------------------------------------------------------

class _GitStatusModel(QSortFilterProxyModel):
    """Adds git status colour coding to a QFileSystemModel."""

    # Map status → foreground colour
    _STATUS_COLORS: dict[FileStatus, str] = {
        FileStatus.MODIFIED:        "#FFCB6B",
        FileStatus.STAGED:          "#C3E88D",
        FileStatus.STAGED_MODIFIED: "#C3E88D",
        FileStatus.UNTRACKED:       "#A6ADC8",
        FileStatus.DELETED:         "#FF5370",
        FileStatus.CONFLICT:        "#FF5370",
        FileStatus.RENAMED:         "#82AAFF",
        FileStatus.CLEAN:           "#CDD6F4",
        FileStatus.IGNORED:         "#585B70",
    }

    # Map status → suffix label
    _STATUS_LABELS: dict[FileStatus, str] = {
        FileStatus.MODIFIED:        " M",
        FileStatus.STAGED:          " A",
        FileStatus.STAGED_MODIFIED: " AM",
        FileStatus.UNTRACKED:       " U",
        FileStatus.DELETED:         " D",
        FileStatus.CONFLICT:        " !",
        FileStatus.RENAMED:         " R",
    }

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._statuses: dict[Path, FileStatus] = {}

    def update_statuses(self, statuses: dict[Path, FileStatus]) -> None:
        self._statuses = statuses
        self.invalidate()

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None

        src_index = self.mapToSource(index)
        model = self.sourceModel()

        if role == Qt.ItemDataRole.ForegroundRole:
            path = Path(model.filePath(src_index))
            status = self._statuses.get(path, FileStatus.CLEAN)
            color_hex = self._STATUS_COLORS.get(status, "#CDD6F4")
            return QColor(color_hex)

        if role == Qt.ItemDataRole.DisplayRole:
            name = super().data(index, role)
            path = Path(model.filePath(src_index))
            status = self._statuses.get(path)
            if status and status != FileStatus.CLEAN:
                label = self._STATUS_LABELS.get(status, "")
                if label:
                    return f"{name}{label}"
            return name

        return super().data(index, role)


# ---------------------------------------------------------------------------
# Filter for hidden / ignored files
# ---------------------------------------------------------------------------

_IGNORED_DIRS = {
    "__pycache__", ".git", ".mypy_cache", ".ruff_cache",
    ".pytest_cache", "node_modules", ".venv", "venv",
    "dist", "build", "*.egg-info",
}


# ---------------------------------------------------------------------------
# File Explorer Widget
# ---------------------------------------------------------------------------

class FileExplorer(QWidget):
    """
    Left-panel file explorer.

    Signals:
        fileOpenRequested(Path)  — user wants to open a file
        fileDeleted(Path)        — file was deleted
        fileRenamed(Path, Path)  — file was renamed
    """

    fileOpenRequested = Signal(object)   # Path
    fileDeleted       = Signal(object)   # Path
    fileRenamed       = Signal(object, object)  # old Path, new Path

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._root: Path | None = None

        self._fs_model = QFileSystemModel()
        self._fs_model.setFilter(
            QDir.Filter.NoDotAndDotDot
            | QDir.Filter.AllDirs
            | QDir.Filter.Files
        )
        self._fs_model.setReadOnly(False)

        self._proxy = _GitStatusModel(self)
        self._proxy.setSourceModel(self._fs_model)
        self._proxy.setDynamicSortFilter(True)
        self._proxy.sort(0, Qt.SortOrder.AscendingOrder)

        self._tree = QTreeView()
        self._tree.setModel(self._proxy)
        self._tree.setHeaderHidden(True)
        # Hide size, type, date columns — only show names
        for col in (1, 2, 3):
            self._tree.hideColumn(col)
        self._tree.setAnimated(True)
        self._tree.setIndentation(16)
        self._tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self._tree.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self._tree.setSortingEnabled(False)

        self._tree.doubleClicked.connect(self._on_double_click)
        self._tree.customContextMenuRequested.connect(self._show_context_menu)

        # Header bar
        self._header = QLabel("EXPLORER")
        self._header.setObjectName("panelHeader")
        self._header.setStyleSheet("font-size:10px; font-weight:700; color:#A6ADC8; padding:6px 8px;")

        # Search filter
        self._search_edit = QLineEdit()
        self._search_edit.setPlaceholderText("Filter files…")
        self._search_edit.setClearButtonEnabled(True)
        self._search_edit.textChanged.connect(self._filter_changed)
        self._search_edit.setVisible(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._header)
        layout.addWidget(self._search_edit)
        layout.addWidget(self._tree)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_root(self, path: Path) -> None:
        """Set the project root directory."""
        self._root = path
        index = self._fs_model.setRootPath(str(path))
        proxy_index = self._proxy.mapFromSource(index)
        self._tree.setRootIndex(proxy_index)

    def update_git_statuses(self, statuses: dict[Path, FileStatus]) -> None:
        self._proxy.update_statuses(statuses)

    def select_file(self, path: Path) -> None:
        """Highlight a file in the tree."""
        src_index = self._fs_model.index(str(path))
        proxy_index = self._proxy.mapFromSource(src_index)
        self._tree.setCurrentIndex(proxy_index)
        self._tree.scrollTo(proxy_index)

    # ------------------------------------------------------------------
    # Event handlers
    # ------------------------------------------------------------------

    def _on_double_click(self, index: QModelIndex) -> None:
        src_index = self._proxy.mapToSource(index)
        path = Path(self._fs_model.filePath(src_index))
        if path.is_file():
            self.fileOpenRequested.emit(path)

    def _filter_changed(self, text: str) -> None:
        self._proxy.setFilterFixedString(text)
        self._proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._proxy.setFilterKeyColumn(0)

    def _show_context_menu(self, pos) -> None:
        index = self._tree.indexAt(pos)
        src_index = self._proxy.mapToSource(index)
        path: Path | None = None
        if index.isValid():
            path = Path(self._fs_model.filePath(src_index))

        menu = QMenu(self)

        if path:
            if path.is_file():
                open_act = menu.addAction("Open")
                open_act.triggered.connect(lambda: self.fileOpenRequested.emit(path))
                menu.addSeparator()

            rename_act = menu.addAction("Rename…")
            rename_act.triggered.connect(lambda: self._rename(path))

            delete_act = menu.addAction("Delete")
            delete_act.triggered.connect(lambda: self._delete(path))

            menu.addSeparator()
            copy_path_act = menu.addAction("Copy Path")
            copy_path_act.triggered.connect(lambda: self._copy_path(path))

            copy_rel_act = menu.addAction("Copy Relative Path")
            copy_rel_act.triggered.connect(lambda: self._copy_rel_path(path))

            menu.addSeparator()

        # Always available
        new_file_act = menu.addAction("New File…")
        new_dir_act  = menu.addAction("New Folder…")

        parent_dir = path.parent if (path and path.is_file()) else (path or self._root)

        new_file_act.triggered.connect(lambda: self._new_file(parent_dir))
        new_dir_act.triggered.connect(lambda: self._new_folder(parent_dir))

        menu.exec(self._tree.viewport().mapToGlobal(pos))

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _rename(self, path: Path) -> None:
        new_name, ok = QInputDialog.getText(
            self, "Rename", "New name:", text=path.name
        )
        if ok and new_name and new_name != path.name:
            new_path = path.parent / new_name
            try:
                path.rename(new_path)
                self.fileRenamed.emit(path, new_path)
            except OSError as exc:
                QMessageBox.critical(self, "Rename Failed", str(exc))

    def _delete(self, path: Path) -> None:
        answer = QMessageBox.question(
            self,
            "Confirm Delete",
            f"Delete '{path.name}'?\nThis cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
            self.fileDeleted.emit(path)
        except OSError as exc:
            QMessageBox.critical(self, "Delete Failed", str(exc))

    def _new_file(self, directory: Path | None) -> None:
        if directory is None:
            directory = self._root
        if directory is None:
            return
        name, ok = QInputDialog.getText(self, "New File", "File name:")
        if ok and name:
            new_path = directory / name
            try:
                new_path.touch(exist_ok=False)
                self.fileOpenRequested.emit(new_path)
            except OSError as exc:
                QMessageBox.critical(self, "Create Failed", str(exc))

    def _new_folder(self, directory: Path | None) -> None:
        if directory is None:
            directory = self._root
        if directory is None:
            return
        name, ok = QInputDialog.getText(self, "New Folder", "Folder name:")
        if ok and name:
            new_path = directory / name
            try:
                new_path.mkdir(parents=False, exist_ok=False)
            except OSError as exc:
                QMessageBox.critical(self, "Create Failed", str(exc))

    def _copy_path(self, path: Path) -> None:
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(str(path))

    def _copy_rel_path(self, path: Path) -> None:
        from PySide6.QtWidgets import QApplication
        if self._root:
            try:
                rel = path.relative_to(self._root)
                QApplication.clipboard().setText(str(rel))
                return
            except ValueError:
                pass
        QApplication.clipboard().setText(str(path))
