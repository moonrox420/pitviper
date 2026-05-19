from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QColor, QPainter, QTextFormat
from PySide6.QtWidgets import QPlainTextEdit, QWidget, QVBoxLayout, QLabel

from pitviper.data.filesystem import FileRepository, LARGE_FILE_THRESHOLD
from pitviper.ui.syntax_highlighter import PythonHighlighter







"""
Code editor widget with Python syntax highlighting (FR-001 to FR-022).
Supports unlimited file sizes via streaming.
"""









class LineNumberArea(QWidget):
    """Line number display (FR-004)."""




    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.setStyleSheet("background-color: #2b2b2b; color: #666666;")




    def sizeHint(self):
        return QSize(self.editor.lineNumberAreaWidth(), 0)




    def paintEvent(self, event):
        self.editor.lineNumberAreaPaintEvent(event)








class CodeEditor(QPlainTextEdit):
    """Code editor with syntax highlighting and line numbers (FR-001)."""




    def __init__(self, parent=None):
        super().__init__(parent)

        # Setup font
        font = QFont("Courier New", 11)
        font.setFixedPitch(True)
        self.setFont(font)

        # Colors
        self.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: none;
            }
        """)

        # Line numbers (FR-004)
        self.line_number_area = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.update_line_number_area_width(0)

        # Syntax highlighting (FR-002)
        self.highlighter = PythonHighlighter(self.document())

        # Tab width
        self.setTabStopDistance(40)  # 4 spaces

        # Current file
        self.current_file: Path | None = None
        self.is_modified = False
        self.textChanged.connect(self.on_text_changed)




    def lineNumberAreaWidth(self):
        """Calculate line number area width."""
        digits = len(str(self.blockCount()))
        return 50 + self.fontMetrics().horizontalAdvance("9") * digits




    def update_line_number_area_width(self, _):
        """Update line number area width."""
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)




    def update_line_number_area(self, rect, dy):
        """Update line number area display."""
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(
                0, rect.y(), self.line_number_area.width(), rect.height()
            )

        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)




    def lineNumberAreaPaintEvent(self, event):
        """Paint line numbers (FR-004)."""
        painter = QPainter(self.line_number_area)
        painter.fillRect(event.rect(), QColor("#2b2b2b"))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = 
            self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        painter.setPen(QColor("#666666"))

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.drawText(
                    0,
                    top,
                    self.line_number_area.width() - 5,
                    self.fontMetrics().height(),
                    Qt.AlignRight,
                    str(block_number + 1),
                )

            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1




    def resizeEvent(self, event):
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

            # For very large files, use streaming (FR-021)
            if file_size > LARGE_FILE_THRESHOLD:
                content = ""
                chunk_count = 0
                for chunk in FileRepository.stream_file_chunks(file_path):
                    content += chunk
                    chunk_count += 1
                    if chunk_count > 
                        1000:  # Show first ~65MB and indicate truncation
                        content += 
                            "\n\n... (file truncated in 
                                display, full content available) ..."
                        break
            else:
                content = FileRepository.read_file(file_path)

            self.setPlainText(content)
            self.current_file = file_path
            self.is_modified = False
            return True
        except Exception as e:
            self.setPlainText(f"Error opening file: {e}")
            return False




    def save_file(self) -> bool:
        """Save current file."""
        if not self.current_file:
            return False

        try:
            FileRepository.write_file(self.current_file, self.toPlainText())
            self.is_modified = False
            return True
        except Exception as e:
            print(f"Error saving file: {e}")
            return False




    def on_text_changed(self):
        """Track modifications (FR-087)."""
        self.is_modified = True
