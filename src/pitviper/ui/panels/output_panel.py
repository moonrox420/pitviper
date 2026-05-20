"""
pitviper.ui.panels.output_panel
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Displays LSP diagnostics, errors, warnings, and general output.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from pitviper.core.models import DiagnosticMessage, DiagnosticSeverity


class OutputPanel(QWidget):
    """Panel for displaying problems and diagnostic messages."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._table = QTableWidget()
        self._table.setColumnCount(5)
        self._table.setHorizontalHeaderLabels(
            ["Severity", "File", "Line", "Message", "Source"]
        )
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setAlternatingRowColors(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._table)

        self._diagnostics: list[DiagnosticMessage] = []

    # ------------------------------------------------------------------

    def add_diagnostic(self, diag: DiagnosticMessage) -> None:
        """Add a single diagnostic message to the output."""
        self._diagnostics.append(diag)
        self._refresh()

    def set_diagnostics(self, diagnostics: list[DiagnosticMessage]) -> None:
        """Replace all diagnostics."""
        self._diagnostics = diagnostics
        self._refresh()

    def clear(self) -> None:
        """Clear all diagnostics."""
        self._diagnostics.clear()
        self._table.setRowCount(0)

    # ------------------------------------------------------------------
    # Private
    # ------------------------------------------------------------------

    def _refresh(self) -> None:
        """Rebuild the table from diagnostics."""
        self._table.setRowCount(0)

        color_error = QColor("#FF5370")
        color_warn = QColor("#FFCB6B")
        color_info = QColor("#89B4FA")
        color_hint = QColor("#A6ADC8")

        for diag in self._diagnostics:
            row = self._table.rowCount()
            self._table.insertRow(row)

            # Severity
            sev_text = diag.severity.name
            sev_color = {
                DiagnosticSeverity.ERROR: color_error,
                DiagnosticSeverity.WARNING: color_warn,
                DiagnosticSeverity.INFORMATION: color_info,
                DiagnosticSeverity.HINT: color_hint,
            }.get(diag.severity, QColor("#CDD6F4"))

            sev_item = QTableWidgetItem(sev_text)
            sev_item.setForeground(sev_color)
            self._table.setItem(row, 0, sev_item)

            # File
            file_item = QTableWidgetItem(diag.file_path.name)
            self._table.setItem(row, 1, file_item)

            # Line
            line_item = QTableWidgetItem(str(diag.line + 1))
            self._table.setItem(row, 2, line_item)

            # Message
            msg_item = QTableWidgetItem(diag.message)
            msg_item.setToolTip(diag.message)
            self._table.setItem(row, 3, msg_item)

            # Source
            src_item = QTableWidgetItem(diag.source)
            self._table.setItem(row, 4, src_item)

        # Resize columns
        for i in range(4):
            self._table.resizeColumnToContents(i)
