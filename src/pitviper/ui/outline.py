from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem

from pitviper.ui.parser import PythonParser, CodeSymbol







"""
Symbol outline panel (FR-089: Symbol outline).
Shows classes, functions, and methods in current file.
"""









class SymbolOutlineWidget(QWidget):
    """Display code symbols and structure."""

    symbol_clicked = Signal(int)  # Emit line number




    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_file: Path | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Symbols"])
        self.tree.itemClicked.connect(self.on_item_clicked)
        layout.addWidget(self.tree)




    def update_symbols(self, file_path: Path) -> None:
        """Parse file and update symbol tree (FR-089)."""
        self.current_file = file_path
        self.tree.clear()

        if file_path.suffix != ".py":
            return

        symbols = PythonParser.parse_file(file_path)

        for symbol in symbols:
            item = QTreeWidgetItem([f"{symbol.type.upper()} {symbol.name}"])
            item.setData(0, Qt.UserRole, symbol.line)
            self.tree.addTopLevelItem(item)

            # Add children (methods)
            if symbol.children:
                for child in symbol.children:
                    child_item = QTreeWidgetItem([f"  def {child.name}"])
                    child_item.setData(0, Qt.UserRole, child.line)
                    item.addChild(child_item)




    def on_item_clicked(self, item: QTreeWidgetItem, column: int) -> None:
        """Jump to symbol location."""
        line = item.data(0, Qt.UserRole)
        if line:
            self.symbol_clicked.emit(line)
