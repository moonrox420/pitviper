from pathlib import Path
import subprocess

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (





"""
Terminal widget (FR-067: Integrated terminal).
Simple VT100-like terminal for running commands.
Full implementation in M2 with proper PTY support.
"""

    QPlainTextEdit,
    QWidget,
    QVBoxLayout,
    QLineEdit,
    QPushButton,
    QHBoxLayout,
)








class TerminalWorker(QThread):
    """Worker thread for terminal commands."""

    output = Signal(str)
    finished = Signal()




    def __init__(self, command: str, cwd: Path | None = None):
        super().__init__()
        self.command = command
        self.cwd = cwd or Path.home()




    def run(self):
        """Run command and capture output."""
        try:
            result = subprocess.run(
                self.command,
                shell=True,
                cwd=str(self.cwd),
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.output.emit(result.stdout)
            if result.stderr:
                self.output.emit(f"[STDERR] {result.stderr}")
        except subprocess.TimeoutExpired:
            self.output.emit("[ERROR] Command timed out after 30 seconds")
        except Exception as e:
            self.output.emit(f"[ERROR] {e}")
        finally:
            self.finished.emit()








class TerminalWidget(QWidget):
    """Terminal emulator (FR-067, FR-068, FR-070)."""




    def __init__(self, parent=None, working_dir: Path | None = None):
        super().__init__(parent)
        self.working_dir = working_dir or Path.home()
        self.worker = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Output display (FR-067)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        font = QFont("Courier New", 10)
        font.setFixedPitch(True)
        self.output.setFont(font)
        self.output.setStyleSheet("""
            QPlainTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                border: none;
            }
        """)
        layout.addWidget(self.output)

        # Command input (FR-067)
        input_layout = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter command...")
        self.input.returnPressed.connect(self.run_command)
        self.input.setFont(font)
        self.input.setStyleSheet("""
            QLineEdit {
                background-color: #2b2b2b;
                color: #d4d4d4;
                border: 1px solid #444444;
                padding: 5px;
            }
        """)

        run_btn = QPushButton("Run")
        run_btn.clicked.connect(self.run_command)

        input_layout.addWidget(self.input)
        input_layout.addWidget(run_btn)
        layout.addLayout(input_layout)




    def run_command(self) -> None:
        """Execute command (FR-075: run selected code in terminal)."""
        command = self.input.text().strip()
        if not command:
            return

        self.output.appendPlainText(f"$ {command}")
        self.input.clear()

        # Run in worker thread
        self.worker = TerminalWorker(command, self.working_dir)
        self.worker.output.connect(lambda msg: self.output.appendPlainText(msg))
        self.worker.finished.connect(lambda: self.output.appendPlainText(""))
        self.worker.start()




    def set_working_dir(self, path: Path) -> None:
        """Set working directory (FR-071)."""
        self.working_dir = path
        self.output.appendPlainText(f"Working directory: {path}")
