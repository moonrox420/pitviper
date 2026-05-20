"""
pitviper.ui.panels.git_panel
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Displays Git status:
- Current branch
- Staged files
- Unstaged/modified files
- Untracked files
- Quick commit form
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from pitviper.core.models import FileStatus
from pitviper.data.git.repository import GitRepository


class GitPanel(QWidget):
    """Git integration panel."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._git: GitRepository | None = None

        # Branch label
        self._branch_label = QLabel("Not a Git repository")
        self._branch_label.setStyleSheet("font-weight:600; color:#89B4FA; padding:4px;")

        # Staged files list
        self._staged_list = QListWidget()
        self._staged_list.setMaximumHeight(120)
        self._staged_list.itemDoubleClicked.connect(self._unstage)
        staged_label = QLabel("Staged Changes")
        staged_label.setStyleSheet("font-size:10px; font-weight:700; color:#A6ADC8;")

        # Unstaged files list
        self._unstaged_list = QListWidget()
        self._unstaged_list.setMaximumHeight(120)
        self._unstaged_list.itemDoubleClicked.connect(self._stage)
        unstaged_label = QLabel("Changes")
        unstaged_label.setStyleSheet("font-size:10px; font-weight:700; color:#A6ADC8;")

        # Commit message input
        self._commit_input = QPlainTextEdit()
        self._commit_input.setPlaceholderText("Commit message...")
        self._commit_input.setMaximumHeight(80)
        self._commit_input.setStyleSheet("padding:4px;")

        # Commit button
        self._commit_btn = QPushButton("Commit")
        self._commit_btn.clicked.connect(self._commit)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        layout.addWidget(self._branch_label)
        layout.addWidget(staged_label)
        layout.addWidget(self._staged_list)
        layout.addWidget(unstaged_label)
        layout.addWidget(self._unstaged_list)
        layout.addWidget(QLabel("Message"))
        layout.addWidget(self._commit_input)
        layout.addWidget(self._commit_btn)
        layout.addStretch()

    # ------------------------------------------------------------------

    def set_repository(self, git: GitRepository) -> None:
        """Set the Git repository to monitor."""
        self._git = git
        self._refresh()

    def _refresh(self) -> None:
        """Update the UI from the current repository state."""
        if self._git is None or not self._git.is_valid:
            self._branch_label.setText("Not a Git repository")
            self._staged_list.clear()
            self._unstaged_list.clear()
            return

        # Update branch
        branch = self._git.current_branch()
        self._branch_label.setText(f"Branch: {branch}")

        # Update files by status
        statuses = self._git.file_statuses()
        self._staged_list.clear()
        self._unstaged_list.clear()

        color_modified = QColor("#FFCB6B")
        color_untracked = QColor("#A6ADC8")
        color_deleted = QColor("#FF5370")

        for path, status in statuses.items():
            if status in (FileStatus.STAGED, FileStatus.STAGED_MODIFIED):
                item = QListWidgetItem(path.name)
                item.setData(Qt.ItemDataRole.UserRole, path)
                self._staged_list.addItem(item)
            elif status in (
                FileStatus.MODIFIED,
                FileStatus.DELETED,
                FileStatus.RENAMED,
                FileStatus.CONFLICT,
            ):
                item = QListWidgetItem(f"{path.name}  {status.name}")
                item.setData(Qt.ItemDataRole.UserRole, path)
                if status == FileStatus.DELETED:
                    item.setForeground(color_deleted)
                else:
                    item.setForeground(color_modified)
                self._unstaged_list.addItem(item)
            elif status == FileStatus.UNTRACKED:
                item = QListWidgetItem(f"[new] {path.name}")
                item.setData(Qt.ItemDataRole.UserRole, path)
                item.setForeground(color_untracked)
                self._unstaged_list.addItem(item)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _stage(self) -> None:
        """Stage selected file."""
        if self._git is None:
            return
        item = self._unstaged_list.currentItem()
        if item:
            path = item.data(Qt.ItemDataRole.UserRole)
            if self._git.stage([path]):
                self._refresh()

    def _unstage(self) -> None:
        """Unstage selected file."""
        if self._git is None:
            return
        item = self._staged_list.currentItem()
        if item:
            path = item.data(Qt.ItemDataRole.UserRole)
            if self._git.unstage([path]):
                self._refresh()

    def _commit(self) -> None:
        """Commit staged changes."""
        if self._git is None:
            return
        msg = self._commit_input.toPlainText().strip()
        if not msg:
            QMessageBox.warning(self, "Commit", "Message cannot be empty")
            return
        if self._git.commit(msg):
            self._commit_input.setPlainText("")
            self._refresh()
            QMessageBox.information(self, "Commit", "Changes committed")
        else:
            QMessageBox.critical(self, "Commit Failed", "Could not commit changes")
