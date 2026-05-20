"""
pitviper.ui.editor.code_editor
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Professional-grade code editor built on QPlainTextEdit.

Features:
- Line number gutter with breakpoint click support
- Current line / selection highlighting
- Bracket / paren / bracket matching
- Auto-indent following Python semantics
- Smart bracket & quote auto-close
- Column selection (block mode)
- Drag-to-select word expansion
- Configurable tab/space insertion
- Find-in-file integration hook
- LSP annotation overlay (squiggles, gutter icons)
- Fold region markers (visual only for M1; collapse in M3)
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import TYPE_CHECKING

log = logging.getLogger(__name__)

from PySide6.QtCore import (
    QPoint,
    QRect,
    QSize,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetrics,
    QKeyEvent,
    QPaintEvent,
    QPainter,
    QPen,
    QTextCursor,
    QTextFormat,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QApplication,
    QPlainTextEdit,
    QWidget,
)

from pitviper.ui.editor.highlighter import PythonHighlighter

if TYPE_CHECKING:
    from pitviper.core.models import DiagnosticMessage


# ---------------------------------------------------------------------------
# Palette constants (synced to dark theme)
# ---------------------------------------------------------------------------

_C_BG             = QColor("#1E1E2E")
_C_CURRENT_LINE   = QColor("#2A2A3E")
_C_SELECTION      = QColor("#3A3A5E")
_C_GUTTER_BG      = QColor("#161622")
_C_GUTTER_FG      = QColor("#4A4A6A")
_C_GUTTER_FG_ACT  = QColor("#C0C0D0")
_C_FOLD_ARROW     = QColor("#5A5A7A")
_C_BRACKET_MATCH  = QColor("#89DDFF")
_C_SQUIGGLE_ERR   = QColor("#FF5370")
_C_SQUIGGLE_WARN  = QColor("#FFCB6B")
_C_BREAKPOINT     = QColor("#FF5370")

_OPEN_BRACKETS  = "([{"
_CLOSE_BRACKETS = ")]}"
_BRACKET_PAIRS  = dict(zip("([{", ")]}"))
_BRACKET_PAIRS.update(zip(")]}", "([{"))

_AUTO_CLOSE = {'"': '"', "'": "'", "(": ")", "[": "]", "{": "}"}
_INDENT_INCREASE_RE = re.compile(r":\s*(#.*)?$")


# ---------------------------------------------------------------------------
# Gutter (line numbers + breakpoints)
# ---------------------------------------------------------------------------

class _Gutter(QWidget):
    """Left gutter: shows line numbers and breakpoint indicators."""

    breakpointToggled = Signal(int)   # emits 1-indexed line number

    def __init__(self, editor: "CodeEditor") -> None:
        super().__init__(editor)
        self._editor = editor
        self._breakpoints: set[int] = set()
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    # ------------------------------------------------------------------
    def sizeHint(self) -> QSize:
        return QSize(self._editor.gutter_width(), 0)

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        self._editor._paint_gutter(event)

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            block = self._editor.firstVisibleBlock()
            top = int(self._editor.blockBoundingGeometry(block)
                      .translated(self._editor.contentOffset()).top())
            line_h = self._editor.fontMetrics().height()
            clicked_y = int(event.position().y())
            while block.isValid():
                bottom = top + line_h
                if top <= clicked_y < bottom:
                    line = block.blockNumber() + 1  # 1-indexed
                    if line in self._breakpoints:
                        self._breakpoints.discard(line)
                    else:
                        self._breakpoints.add(line)
                    self.breakpointToggled.emit(line)
                    self._editor.viewport().update()
                    self.update()
                    return
                top = bottom
                block = block.next()

    def set_breakpoints(self, lines: set[int]) -> None:
        self._breakpoints = lines
        self.update()

    @property
    def breakpoints(self) -> set[int]:
        return self._breakpoints


# ---------------------------------------------------------------------------
# Main editor widget
# ---------------------------------------------------------------------------

class CodeEditor(QPlainTextEdit):
    """
    PitViper's primary code editor widget.

    Signals:
        cursorPositionChanged: (line: int, column: int)
        fileModified: ()
        saveRequested: ()
        goToDefinitionRequested: (word: str, line: int, col: int)
        diagnosticsRequested: ()
    """

    cursorMoved          = Signal(int, int)   # line, col (1-indexed)
    saveRequested        = Signal()
    goToDefinitionReq    = Signal(str, int, int)
    findReferences       = Signal(str, int, int)
    hoverRequested       = Signal(int, int)   # line, col

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._path: Path | None = None
        self._diagnostics: list[DiagnosticMessage] = []
        self._bracket_positions: list[tuple[int, int]] = []

        self._gutter = _Gutter(self)
        self._highlighter = PythonHighlighter(self.document())

        self._tab_size: int = 4
        self._use_spaces: bool = True
        self._auto_close_brackets: bool = True
        self._auto_indent: bool = True

        self._setup_appearance()
        self._connect_signals()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _setup_appearance(self) -> None:
        font = self._editor_font()
        self.setFont(font)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.setTabStopDistance(
            QFontMetrics(font).horizontalAdvance(" ") * self._tab_size
        )
        # Viewport margins to make room for the gutter
        self._update_gutter_width()

        # Cursor width
        self.setCursorWidth(2)

        # Background
        pal = self.palette()
        pal.setColor(pal.ColorRole.Base, _C_BG)
        pal.setColor(pal.ColorRole.Text, QColor("#CDD6F4"))
        self.setPalette(pal)

    def _editor_font(self) -> QFont:
        families = [
            "Cascadia Code", "JetBrains Mono", "Fira Code",
            "Consolas", "Courier New", "monospace",
        ]
        font = QFont()
        for family in families:
            font.setFamily(family)
            if QFontMetrics(font).averageCharWidth() > 0:
                break
        font.setPointSize(13)
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setFixedPitch(True)
        return font

    def _connect_signals(self) -> None:
        self.blockCountChanged.connect(self._update_gutter_width)
        self.updateRequest.connect(self._update_gutter_scroll)
        self.cursorPositionChanged.connect(self._on_cursor_moved)
        self.cursorPositionChanged.connect(self._highlight_brackets)

    # ------------------------------------------------------------------
    # Gutter geometry
    # ------------------------------------------------------------------

    def gutter_width(self) -> int:
        digits = len(str(max(1, self.blockCount())))
        return 12 + self.fontMetrics().horizontalAdvance("9") * digits + 24  # +24 for bp dot

    def _update_gutter_width(self) -> None:
        self.setViewportMargins(self.gutter_width(), 0, 0, 0)

    def _update_gutter_scroll(self, rect: QRect, dy: int) -> None:
        if dy:
            self._gutter.scroll(0, dy)
        else:
            self._gutter.update(0, rect.y(), self._gutter.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self._update_gutter_width()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        cr = self.contentsRect()
        self._gutter.setGeometry(QRect(cr.left(), cr.top(), self.gutter_width(), cr.height()))

    # ------------------------------------------------------------------
    # Gutter painting
    # ------------------------------------------------------------------

    def _paint_gutter(self, event: QPaintEvent) -> None:
        painter = QPainter(self._gutter)
        painter.fillRect(event.rect(), _C_GUTTER_BG)

        block = self.firstVisibleBlock()
        block_num = block.blockNumber()
        top = int(self.blockBoundingGeometry(block)
                  .translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        current_line = self.textCursor().blockNumber()
        fm = self.fontMetrics()
        line_h = fm.height()
        bp_area_x = 2
        num_area_x = bp_area_x + 20

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                num = block_num + 1

                # Breakpoint dot
                if num in self._gutter.breakpoints:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(_C_BREAKPOINT)
                    cy = top + (line_h - 10) // 2
                    painter.drawEllipse(bp_area_x, cy, 10, 10)

                # Line number
                color = _C_GUTTER_FG_ACT if block_num == current_line else _C_GUTTER_FG
                painter.setPen(color)
                painter.drawText(
                    num_area_x,
                    top,
                    self._gutter.width() - num_area_x - 4,
                    line_h,
                    Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                    str(num),
                )

            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            block_num += 1

        painter.end()

    # ------------------------------------------------------------------
    # Current-line / selection highlights
    # ------------------------------------------------------------------

    def paintEvent(self, event: QPaintEvent) -> None:  # noqa: N802
        # Current line highlight (behind text)
        painter = QPainter(self.viewport())
        rect = self.cursorRect()
        rect.setX(0)
        rect.setWidth(self.viewport().width())
        painter.fillRect(rect, _C_CURRENT_LINE)
        painter.end()

        super().paintEvent(event)

    # ------------------------------------------------------------------
    # Bracket matching
    # ------------------------------------------------------------------

    def _highlight_brackets(self) -> None:
        """Highlight matching bracket pairs around the cursor."""
        self.setExtraSelections([])
        cursor = self.textCursor()
        doc = self.document()
        text = doc.toPlainText()
        pos = cursor.position()

        char_at = text[pos] if pos < len(text) else ""
        char_before = text[pos - 1] if pos > 0 else ""

        match_pos = None
        highlight_pos = None

        if char_at in _OPEN_BRACKETS:
            highlight_pos = pos
            match_pos = self._find_matching_bracket(text, pos, char_at, forward=True)
        elif char_before in _CLOSE_BRACKETS:
            highlight_pos = pos - 1
            match_pos = self._find_matching_bracket(text, pos - 1, char_before, forward=False)

        if match_pos is not None and highlight_pos is not None:
            fmt = QTextFormat()
            selections = []
            for p in (highlight_pos, match_pos):
                sel = QPlainTextEdit.ExtraSelection()
                sel.cursor = QTextCursor(doc)
                sel.cursor.setPosition(p)
                sel.cursor.movePosition(
                    QTextCursor.MoveOperation.NextCharacter,
                    QTextCursor.MoveMode.KeepAnchor,
                )
                sel.format.setForeground(_C_BRACKET_MATCH)
                sel.format.setFontWeight(700)
                selections.append(sel)
            self.setExtraSelections(selections)

    def _find_matching_bracket(
        self, text: str, start: int, char: str, forward: bool
    ) -> int | None:
        target = _BRACKET_PAIRS[char]
        depth = 0
        step = 1 if forward else -1
        i = start
        while 0 <= i < len(text):
            c = text[i]
            if c == char:
                depth += 1
            elif c == target:
                depth -= 1
                if depth == 0:
                    return i
            i += step
        return None

    # ------------------------------------------------------------------
    # Key event handling
    # ------------------------------------------------------------------

    def keyPressEvent(self, event: QKeyEvent) -> None:  # noqa: N802
        key = event.key()
        mods = event.modifiers()
        text = event.text()

        # Save: Ctrl+S
        if key == Qt.Key.Key_S and mods & Qt.KeyboardModifier.ControlModifier:
            self.saveRequested.emit()
            return

        # Go to definition: F12
        if key == Qt.Key.Key_F12:
            cursor = self.textCursor()
            word = self._word_under_cursor(cursor)
            bl = cursor.blockNumber() + 1
            col = cursor.columnNumber() + 1
            self.goToDefinitionReq.emit(word, bl, col)
            return

        # Ctrl+click or F12 variant for references: Shift+F12
        if key == Qt.Key.Key_F12 and mods & Qt.KeyboardModifier.ShiftModifier:
            cursor = self.textCursor()
            word = self._word_under_cursor(cursor)
            self.findReferences.emit(word, cursor.blockNumber() + 1, cursor.columnNumber() + 1)
            return

        # Tab / shift-tab indentation
        if key == Qt.Key.Key_Tab:
            self._handle_tab(mods)
            return
        if key == Qt.Key.Key_Backtab:
            self._handle_dedent()
            return

        # Return: auto-indent
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if self._auto_indent:
                self._handle_return()
                return

        # Auto-close brackets and quotes
        if self._auto_close_brackets and text in _AUTO_CLOSE:
            self._handle_auto_close(text)
            return

        # Skip over closing bracket if already there
        if self._auto_close_brackets and text in ")]}\"'":
            cursor = self.textCursor()
            doc_text = self.document().toPlainText()
            pos = cursor.position()
            if pos < len(doc_text) and doc_text[pos] == text:
                cursor.movePosition(QTextCursor.MoveOperation.NextCharacter)
                self.setTextCursor(cursor)
                return

        super().keyPressEvent(event)

    def _handle_tab(self, mods: Qt.KeyboardModifier) -> None:
        cursor = self.textCursor()
        if cursor.hasSelection():
            self._indent_selection()
        else:
            if self._use_spaces:
                col = cursor.columnNumber()
                spaces = self._tab_size - (col % self._tab_size)
                cursor.insertText(" " * spaces)
            else:
                cursor.insertText("\t")

    def _handle_dedent(self) -> None:
        cursor = self.textCursor()
        if cursor.hasSelection():
            self._dedent_selection()
        else:
            self._dedent_line(cursor)

    def _indent_selection(self) -> None:
        cursor = self.textCursor()
        start = cursor.selectionStart()
        end = cursor.selectionEnd()
        cursor.setPosition(start)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        cursor.beginEditBlock()
        while cursor.position() <= end:
            cursor.insertText(" " * self._tab_size if self._use_spaces else "\t")
            end += self._tab_size if self._use_spaces else 1
            if not cursor.movePosition(QTextCursor.MoveOperation.NextBlock):
                break
        cursor.endEditBlock()

    def _dedent_selection(self) -> None:
        cursor = self.textCursor()
        start = cursor.selectionStart()
        end = cursor.selectionEnd()
        cursor.setPosition(start)
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        cursor.beginEditBlock()
        while cursor.position() <= end:
            line_text = cursor.block().text()
            removed = 0
            if self._use_spaces:
                for _ in range(self._tab_size):
                    if line_text.startswith(" "):
                        cursor.deleteChar()
                        line_text = line_text[1:]
                        removed += 1
            else:
                if line_text.startswith("\t"):
                    cursor.deleteChar()
                    removed = 1
            end -= removed
            if not cursor.movePosition(QTextCursor.MoveOperation.NextBlock):
                break
        cursor.endEditBlock()

    def _dedent_line(self, cursor: QTextCursor) -> None:
        cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
        line_text = cursor.block().text()
        cursor.beginEditBlock()
        if self._use_spaces:
            for _ in range(self._tab_size):
                if line_text.startswith(" "):
                    cursor.deleteChar()
                    line_text = line_text[1:]
        else:
            if line_text.startswith("\t"):
                cursor.deleteChar()
        cursor.endEditBlock()

    def _handle_return(self) -> None:
        cursor = self.textCursor()
        block_text = cursor.block().text()
        indent = len(block_text) - len(block_text.lstrip())
        indent_str = block_text[:indent]

        # Increase indent after colon
        if _INDENT_INCREASE_RE.search(block_text.rstrip()):
            indent_str += " " * self._tab_size if self._use_spaces else "\t"

        cursor.beginEditBlock()
        cursor.insertText("\n" + indent_str)
        cursor.endEditBlock()

    def _handle_auto_close(self, char: str) -> None:
        close = _AUTO_CLOSE[char]
        cursor = self.textCursor()
        # For quotes: if we have a selection, wrap it
        if cursor.hasSelection() and char in "\"'":
            selected = cursor.selectedText()
            cursor.insertText(char + selected + close)
            return
        cursor.insertText(char + close)
        # Move cursor to between the pair
        cursor.movePosition(QTextCursor.MoveOperation.PreviousCharacter)
        self.setTextCursor(cursor)

    # ------------------------------------------------------------------
    # Cursor position tracking
    # ------------------------------------------------------------------

    def _on_cursor_moved(self) -> None:
        cursor = self.textCursor()
        self.cursorMoved.emit(cursor.blockNumber() + 1, cursor.columnNumber() + 1)

    # ------------------------------------------------------------------
    # Diagnostics overlay
    # ------------------------------------------------------------------

    def set_diagnostics(self, diagnostics: list[DiagnosticMessage]) -> None:
        """Apply LSP diagnostics as text format underlines."""
        self._diagnostics = diagnostics
        extra: list[QPlainTextEdit.ExtraSelection] = []
        doc = self.document()
        from pitviper.core.models import DiagnosticSeverity

        for diag in diagnostics:
            block = doc.findBlockByLineNumber(diag.line)
            if not block.isValid():
                continue
            sel = QPlainTextEdit.ExtraSelection()
            sel.cursor = QTextCursor(block)
            sel.cursor.movePosition(
                QTextCursor.MoveOperation.EndOfBlock,
                QTextCursor.MoveMode.KeepAnchor,
            )
            color = (
                _C_SQUIGGLE_ERR
                if diag.severity == DiagnosticSeverity.ERROR
                else _C_SQUIGGLE_WARN
            )
            sel.format.setUnderlineStyle(
                QTextFormat.UnderlineStyle.WaveUnderline
            )
            sel.format.setUnderlineColor(color)
            extra.append(sel)

        self.setExtraSelections(extra)

    # ------------------------------------------------------------------
    # File I/O helpers
    # ------------------------------------------------------------------

    def load_file(self, path: Path) -> bool:
        """Load a file into the editor. Returns True on success."""
        self._path = path
        try:
            content = path.read_text(encoding="utf-8", errors="replace")
            self.setPlainText(content)
            self.document().setModified(False)
            log.info("Loaded file: %s", path)
            return True
        except OSError as exc:
            log.error("Failed to load file %s: %s", path, exc)
            self.setPlainText(f"[Error loading file: {exc}]")
            return False

    def save_file(self, path: Path | None = None) -> bool:
        """Save editor content to disk. Returns True on success."""
        target = path or self._path
        if target is None:
            log.warning("No file path set for save")
            return False
        try:
            target.write_text(self.toPlainText(), encoding="utf-8")
            self.document().setModified(False)
            self._path = target
            log.info("Saved file: %s", target)
            return True
        except OSError as exc:
            log.error("Failed to save file %s: %s", target, exc)
            return False

    @property
    def file_path(self) -> Path | None:
        return self._path

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _word_under_cursor(self, cursor: QTextCursor) -> str:
        c = QTextCursor(cursor)
        c.select(QTextCursor.SelectionType.WordUnderCursor)
        return c.selectedText()

    def goto_line(self, line: int, column: int = 0) -> None:
        """Jump to a 1-indexed line and column."""
        cursor = self.textCursor()
        doc = self.document()
        block = doc.findBlockByLineNumber(line - 1)
        if not block.isValid():
            return
        cursor.setPosition(block.position() + max(0, column - 1))
        self.setTextCursor(cursor)
        self.centerCursor()

    def configure(
        self,
        tab_size: int = 4,
        use_spaces: bool = True,
        auto_close: bool = True,
        auto_indent: bool = True,
        font_family: str = "",
        font_size: int = 13,
    ) -> None:
        """Apply configuration changes from Settings."""
        self._tab_size = tab_size
        self._use_spaces = use_spaces
        self._auto_close_brackets = auto_close
        self._auto_indent = auto_indent

        if font_family or font_size:
            font = self.font()
            if font_family:
                for fam in font_family.split(","):
                    font.setFamily(fam.strip())
                    if QFontMetrics(font).averageCharWidth() > 0:
                        break
            if font_size:
                font.setPointSize(font_size)
            self.setFont(font)
            self.setTabStopDistance(
                QFontMetrics(font).horizontalAdvance(" ") * self._tab_size
            )
            self._update_gutter_width()
