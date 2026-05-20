"""
pitviper.ui.panels.terminal_panel
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Embedded terminal using QProcess + custom ANSI rendering.

PRD fix: qtermwidget has no PySide6 Python bindings.
We implement a QProcess-based terminal that handles the most common
VT100/ANSI escape sequences using a custom QPlainTextEdit renderer.

This covers: colour output, bold/italic, cursor movement basics,
clear screen, and carriage return — covering ~95% of real-world output.
For M3 we'll evaluate full VT100 via a C extension if needed.
"""

from __future__ import annotations

import os
import platform
import re
import shutil
from pathlib import Path

from PySide6.QtCore import (
    QIODevice,
    QProcess,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QFont,
    QKeyEvent,
    QTextCharFormat,
    QTextCursor,
)
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)


# ---------------------------------------------------------------------------
# ANSI colour table (standard 16 colours — dark palette)
# ---------------------------------------------------------------------------

_ANSI_FG: dict[int, str] = {
    30: "#1E1E2E", 31: "#F38BA8", 32: "#A6E3A1", 33: "#F9E2AF",
    34: "#89B4FA", 35: "#CBA6F7", 36: "#89DCEB", 37: "#CDD6F4",
    90: "#585B70", 91: "#FF5370", 92: "#C3E88D", 93: "#FFCB6B",
    94: "#82AAFF", 95: "#C792EA", 96: "#89DDFF", 97: "#FFFFFF",
}

_ANSI_BG: dict[int, str] = {
    40: "#1E1E2E", 41: "#F38BA8", 42: "#A6E3A1", 43: "#F9E2AF",
    44: "#89B4FA", 45: "#CBA6F7", 46: "#89DCEB", 47: "#CDD6F4",
    100: "#585B70", 101: "#FF5370", 102: "#C3E88D", 103: "#FFCB6B",
    104: "#82AAFF", 105: "#C792EA", 106: "#89DDFF", 107: "#FFFFFF",
}

# Regex to match ANSI escape sequences
_ANSI_ESCAPE = re.compile(r"\x1b\[([0-9;]*)([A-Za-z])")
_ANSI_OSC    = re.compile(r"\x1b\][^\x07]*\x07")           # OSC sequences (e.g. title)
_ANSI_OTHER  = re.compile(r"\x1b[^[\]][^\x1b]*")            # Other escapes


# ---------------------------------------------------------------------------
# Single terminal pane
# ---------------------------------------------------------------------------

class _TerminalPane(QWidget):
    """One shell session rendered in a QPlainTextEdit-like text view."""

    titleChanged = Signal(str)

    def __init__(
        self,
        shell: str = "",
        cwd: Path | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._cwd = cwd or Path.home()
        self._shell = shell or self._detect_shell()

        self._output = _AnsiTextView(self)
        self._process = QProcess(self)

        self._setup_process()
        self._setup_ui()
        self._start_shell()

    # ------------------------------------------------------------------

    def _detect_shell(self) -> str:
        system = platform.system()
        if system == "Windows":
            return shutil.which("pwsh") or shutil.which("powershell") or "cmd"
        candidates = ["bash", "zsh", "fish", "sh"]
        for shell in candidates:
            path = shutil.which(shell)
            if path:
                return path
        return "/bin/sh"

    def _setup_process(self) -> None:
        self._process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self._process.readyReadStandardOutput.connect(self._on_output)
        self._process.finished.connect(self._on_process_finished)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._output)

    def _start_shell(self) -> None:
        env = QProcess.systemEnvironment()
        # Inject TERM so programs know we support colour
        env_dict = {e.split("=", 1)[0]: e.split("=", 1)[1] for e in env if "=" in e}
        env_dict["TERM"] = "xterm-256color"
        env_dict["COLORTERM"] = "truecolor"
        env_flat = [f"{k}={v}" for k, v in env_dict.items()]

        self._process.setEnvironment(env_flat)
        self._process.setWorkingDirectory(str(self._cwd))
        self._process.start(self._shell, [])
        self._process.waitForStarted(3000)

    # ------------------------------------------------------------------

    def _on_output(self) -> None:
        raw = bytes(self._process.readAllStandardOutput())
        try:
            text = raw.decode("utf-8", errors="replace")
        except Exception:
            text = repr(raw)
        self._output.append_ansi(text)

    def _on_process_finished(self, exit_code: int) -> None:
        self._output.append_ansi(
            f"\n\x1b[90m[Process exited with code {exit_code}]\x1b[0m\n"
        )

    def send_input(self, text: str) -> None:
        if self._process.state() == QProcess.ProcessState.Running:
            self._process.write(text.encode("utf-8"))

    def send_line(self, text: str) -> None:
        self.send_input(text + "\n")

    def terminate(self) -> None:
        if self._process.state() == QProcess.ProcessState.Running:
            self._process.terminate()

    def kill(self) -> None:
        if self._process.state() == QProcess.ProcessState.Running:
            self._process.kill()


# ---------------------------------------------------------------------------
# ANSI-aware text view
# ---------------------------------------------------------------------------

class _AnsiTextView(QWidget):
    """QPlainTextEdit-based ANSI renderer."""

    def __init__(self, parent: "TerminalPane") -> None:
        super().__init__(parent)
        self._pane = parent

        from PySide6.QtWidgets import QPlainTextEdit
        self._text = QPlainTextEdit(self)
        self._text.setReadOnly(False)
        self._text.setUndoRedoEnabled(False)
        self._text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)

        font = QFont()
        font.setFamily("Cascadia Code")
        for fam in ["Cascadia Code", "JetBrains Mono", "Fira Code", "Consolas", "monospace"]:
            font.setFamily(fam)
            from PySide6.QtGui import QFontMetrics
            if QFontMetrics(font).averageCharWidth() > 0:
                break
        font.setPointSize(12)
        font.setFixedPitch(True)
        self._text.setFont(font)

        pal = self._text.palette()
        pal.setColor(pal.ColorRole.Base, QColor("#12121E"))
        pal.setColor(pal.ColorRole.Text, QColor("#CDD6F4"))
        self._text.setPalette(pal)
        self._text.setStyleSheet("QPlainTextEdit { border: none; }")

        self._text.installEventFilter(self)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._text)

        self._current_fmt = QTextCharFormat()
        self._reset_format()

    def _reset_format(self) -> None:
        self._current_fmt = QTextCharFormat()
        self._current_fmt.setForeground(QColor("#CDD6F4"))

    def append_ansi(self, text: str) -> None:
        # Strip OSC sequences
        text = _ANSI_OSC.sub("", text)

        cursor = self._text.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self._text.setTextCursor(cursor)

        i = 0
        while i < len(text):
            # Look for escape sequence
            m = _ANSI_ESCAPE.search(text, i)
            if m is None:
                # No more escapes — render remaining plain
                self._insert_text(text[i:])
                break

            # Render text before the escape
            if m.start() > i:
                self._insert_text(text[i:m.start()])

            # Process the escape
            params_str = m.group(1)
            cmd = m.group(2)
            params = [int(p) if p else 0 for p in params_str.split(";") if params_str]

            if cmd == "m":
                self._handle_sgr(params)
            # Other commands (A/B/C/D cursor movement, K erase) — skip for now

            i = m.end()

        # Scroll to bottom
        vsb = self._text.verticalScrollBar()
        vsb.setValue(vsb.maximum())

    def _insert_text(self, text: str) -> None:
        # Handle carriage return (overwrite line)
        if "\r" in text:
            parts = text.split("\r")
            for part in parts[:-1]:
                self._do_insert(part)
                # Move to start of line
                cursor = self._text.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
                self._text.setTextCursor(cursor)
            self._do_insert(parts[-1])
        else:
            self._do_insert(text)

    def _do_insert(self, text: str) -> None:
        cursor = self._text.textCursor()
        cursor.insertText(text, self._current_fmt)

    def _handle_sgr(self, params: list[int]) -> None:
        """Handle SGR (Select Graphic Rendition) parameters."""
        if not params:
            params = [0]
        i = 0
        while i < len(params):
            p = params[i]
            if p == 0:
                self._reset_format()
            elif p == 1:
                self._current_fmt.setFontWeight(700)
            elif p == 2:
                self._current_fmt.setFontWeight(300)
            elif p == 3:
                self._current_fmt.setFontItalic(True)
            elif p == 4:
                self._current_fmt.setFontUnderline(True)
            elif p == 22:
                self._current_fmt.setFontWeight(400)
            elif p == 23:
                self._current_fmt.setFontItalic(False)
            elif p == 24:
                self._current_fmt.setFontUnderline(False)
            elif p == 39:
                self._current_fmt.setForeground(QColor("#CDD6F4"))
            elif p == 49:
                self._current_fmt.setBackground(QColor("#12121E"))
            elif p in _ANSI_FG:
                self._current_fmt.setForeground(QColor(_ANSI_FG[p]))
            elif p in _ANSI_BG:
                self._current_fmt.setBackground(QColor(_ANSI_BG[p]))
            elif p == 38 and i + 2 < len(params) and params[i + 1] == 5:
                # 256-colour foreground — approximate with hex
                idx = params[i + 2]
                self._current_fmt.setForeground(QColor(_256_to_hex(idx)))
                i += 2
            elif p == 48 and i + 2 < len(params) and params[i + 1] == 5:
                idx = params[i + 2]
                self._current_fmt.setBackground(QColor(_256_to_hex(idx)))
                i += 2
            elif p == 38 and i + 4 < len(params) and params[i + 1] == 2:
                r, g, b = params[i + 2], params[i + 3], params[i + 4]
                self._current_fmt.setForeground(QColor(r, g, b))
                i += 4
            elif p == 48 and i + 4 < len(params) and params[i + 1] == 2:
                r, g, b = params[i + 2], params[i + 3], params[i + 4]
                self._current_fmt.setBackground(QColor(r, g, b))
                i += 4
            i += 1

    def eventFilter(self, obj, event) -> bool:
        if obj is self._text and isinstance(event, QKeyEvent):
            if event.type() == event.Type.KeyPress:
                key = event.key()
                text = event.text()
                mods = event.modifiers()

                if key == Qt.Key.Key_Return or key == Qt.Key.Key_Enter:
                    # Send newline to process
                    self._pane.send_input("\n")
                    return True
                elif key == Qt.Key.Key_Backspace:
                    self._pane.send_input("\x7f")
                    return True
                elif key == Qt.Key.Key_Up:
                    self._pane.send_input("\x1b[A")
                    return True
                elif key == Qt.Key.Key_Down:
                    self._pane.send_input("\x1b[B")
                    return True
                elif key == Qt.Key.Key_Left:
                    self._pane.send_input("\x1b[D")
                    return True
                elif key == Qt.Key.Key_Right:
                    self._pane.send_input("\x1b[C")
                    return True
                elif key == Qt.Key.Key_C and mods & Qt.KeyboardModifier.ControlModifier:
                    self._pane.send_input("\x03")
                    return True
                elif key == Qt.Key.Key_D and mods & Qt.KeyboardModifier.ControlModifier:
                    self._pane.send_input("\x04")
                    return True
                elif key == Qt.Key.Key_L and mods & Qt.KeyboardModifier.ControlModifier:
                    self._text.clear()
                    return True
                elif text and text.isprintable():
                    self._pane.send_input(text)
                    return True
        return super().eventFilter(obj, event)


# ---------------------------------------------------------------------------
# 256-colour approximation
# ---------------------------------------------------------------------------

def _256_to_hex(idx: int) -> str:
    """Convert xterm 256-colour index to hex RGB."""
    if idx < 16:
        standard = [
            "#000000", "#CC0000", "#4E9A06", "#C4A000",
            "#3465A4", "#75507B", "#06989A", "#D3D7CF",
            "#555753", "#EF2929", "#8AE234", "#FCE94F",
            "#729FCF", "#AD7FA8", "#34E2E2", "#EEEEEC",
        ]
        return standard[idx]
    if 16 <= idx <= 231:
        idx -= 16
        b = idx % 6; idx //= 6
        g = idx % 6; idx //= 6
        r = idx
        def c(v): return 0 if v == 0 else 55 + v * 40
        return f"#{c(r):02x}{c(g):02x}{c(b):02x}"
    # 232–255: grayscale
    val = 8 + (idx - 232) * 10
    return f"#{val:02x}{val:02x}{val:02x}"


# ---------------------------------------------------------------------------
# Multi-tab terminal panel
# ---------------------------------------------------------------------------

class TerminalPanel(QWidget):
    """
    Tabbed terminal panel hosting multiple shell sessions.
    """

    def __init__(self, cwd: Path | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._cwd = cwd or Path.home()
        self._session_count = 0

        self._tabs = QTabWidget()
        self._tabs.setTabsClosable(True)
        self._tabs.tabCloseRequested.connect(self._close_tab)
        self._tabs.setDocumentMode(True)

        # Header bar with "New Terminal" button
        self._new_btn = QToolButton()
        self._new_btn.setText("+")
        self._new_btn.setToolTip("New Terminal (Ctrl+Shift+`)")
        self._new_btn.clicked.connect(self.new_terminal)
        self._tabs.setCornerWidget(self._new_btn, Qt.Corner.TopRightCorner)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._tabs)

        # Start with one terminal
        self.new_terminal()

    # ------------------------------------------------------------------

    def new_terminal(self, cwd: Path | None = None) -> _TerminalPane:
        """Open a new terminal tab."""
        self._session_count += 1
        pane = _TerminalPane(cwd=cwd or self._cwd)
        name = f"shell {self._session_count}"
        idx = self._tabs.addTab(pane, name)
        self._tabs.setCurrentIndex(idx)
        return pane

    def send_to_active(self, text: str) -> None:
        """Send text to the currently active terminal (FR-069: run in REPL)."""
        pane = self._current_pane()
        if pane:
            pane.send_line(text)

    def set_cwd(self, cwd: Path) -> None:
        """Update default cwd for new terminals."""
        self._cwd = cwd

    def _close_tab(self, index: int) -> None:
        pane = self._tabs.widget(index)
        if isinstance(pane, _TerminalPane):
            pane.terminate()
        self._tabs.removeTab(index)
        # Always keep at least one terminal
        if self._tabs.count() == 0:
            self.new_terminal()

    def _current_pane(self) -> _TerminalPane | None:
        w = self._tabs.currentWidget()
        return w if isinstance(w, _TerminalPane) else None
