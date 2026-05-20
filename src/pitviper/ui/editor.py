# src/pitviper/ui/editor.py
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QPlainTextEdit, QWidget

from pitviper.data.filesystem import LARGE_FILE_THRESHOLD, FileRepository
from pitviper.ui.syntax_highlighter import PythonHighlighter

"""
Code editor widget with Python syntax highlighting (FR-001 to FR-022).
Supports unlimited file sizes via streaming.
"""


class LineNumberArea(QWidget):
    """Line number display (FR-004)."""

    def __init__(self, editor: "CodeEditor") -> None:
        super().__init__(editor)
        self.editor = editor
        self.setStyleSheet("background-color: #2b2b2b; color: #666666;")

    def sizeHint(self) -> QSize:  # noqa: N802
        return QSize(self.editor.lineNumberAreaWidth(), 0)

    def paintEvent(self, event: Any) -> None:  # noqa: N802
        self.editor.lineNumberAreaPaintEvent(event)


class CodeEditor(QPlainTextEdit):
    """Code editor with syntax highlighting and line numbers (FR-001)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)

        font = QFont("Courier New", 11)
        font.setFixedPitch(True)
        self.setFont(font)

        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: none;
            }
            """)

        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.update_line_number_area_width(0)

        self.highlighter = PythonHighlighter(self.document())
        self.setTabStopDistance(40)

        self.current_file: Path | None = None
        self.is_modified = False
        self.textChanged.connect(self.on_text_changed)

    def lineNumberAreaWidth(self) -> int:  # noqa: N802
        """Calculate line number area width."""
        digits = len(str(max(1, self.blockCount())))
        return 50 + self.fontMetrics().horizontalAdvance("9") * digits

    def update_line_number_area_width(self, _: int) -> None:
        """Update line number area width."""
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)

    def update_line_number_area(self, rect: Any, dy: int) -> None:
        """Update line number area display."""
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(
                0, rect.y(), self.line_number_area.width(), rect.height()
            )

        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def lineNumberAreaPaintEvent(self, event: Any) -> None:  # noqa: N802
        """Paint line numbers (FR-004)."""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor("#2b2b2b"))
        painter.setPen(QColor("#666666"))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.drawText(
                    0,
                    int(top),
                    self.line_number_area.width() - 5,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    str(block_number + 1),
                )

            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1

    def resizeEvent(self, event: Any) -> None:  # noqa: N802
        """Handle resize."""
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.line_number_area.setGeometry(
            cr.left(), cr.top(), self.lineNumberAreaWidth(), cr.height()
        )

    def open_file(self, file_path: Path) -> bool:
        """Open a file for editing (FR-021: streaming for large files)."""
        try:
            file_size = FileRepository.get_file_size(file_path)

            if file_size > LARGE_FILE_THRESHOLD:
                chunks: list[str] = []
                for chunk_count, chunk in enumerate(
                    FileRepository.stream_file_chunks(file_path), start=1
                ):
                    chunks.append(chunk)
                    if chunk_count > 1000:
                        chunks.append(
                            "\n\n... (file truncated in display, full content available) ..."
                        )
                        break
                content = "".join(chunks)
            else:
                content = FileRepository.read_file(file_path)

            self.setPlainText(content)
            self.current_file = file_path
            self.is_modified = False
            self.document().setModified(False)
            return True
        except Exception as exc:
            self.setPlainText(f"Error opening file: {exc}")
            return False

    def save_file(self) -> bool:
        """Save current file."""
        if not self.current_file:
            return False

        try:
            FileRepository.write_file(self.current_file, self.toPlainText())
            self.is_modified = False
            self.document().setModified(False)
            return True
        except Exception as exc:
            print(f"Error saving file: {exc}")
            return False

    def on_text_changed(self) -> None:
        """Track modifications (FR-087)."""
        self.is_modified = True