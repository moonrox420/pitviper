"""
pitviper.ui.themes.dark_theme
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Viper Dark — PitViper's default theme.
QSS stylesheet loaded at runtime.
"""

from __future__ import annotations


VIPER_DARK_QSS = """
/* =========================================================
   Viper Dark — PitViper Default Theme
   ========================================================= */

/* ─── Global ─────────────────────────────────────────────── */
* {
    color: #CDD6F4;
    font-family: "Inter", "Segoe UI", "SF Pro Display", system-ui, sans-serif;
    font-size: 12px;
    outline: none;
}

QMainWindow, QDialog, QWidget {
    background-color: #1E1E2E;
}

/* ─── Menu Bar ───────────────────────────────────────────── */
QMenuBar {
    background-color: #181825;
    color: #CDD6F4;
    padding: 2px;
    border-bottom: 1px solid #313244;
}

QMenuBar::item {
    padding: 4px 10px;
    border-radius: 4px;
}

QMenuBar::item:selected,
QMenuBar::item:pressed {
    background-color: #313244;
}

QMenu {
    background-color: #1E1E2E;
    border: 1px solid #313244;
    border-radius: 6px;
    padding: 4px;
}

QMenu::item {
    padding: 5px 28px 5px 12px;
    border-radius: 4px;
}

QMenu::item:selected {
    background-color: #45475A;
}

QMenu::item:disabled {
    color: #585B70;
}

QMenu::separator {
    height: 1px;
    background-color: #313244;
    margin: 4px 8px;
}

/* ─── Toolbar ────────────────────────────────────────────── */
QToolBar {
    background-color: #181825;
    border-bottom: 1px solid #313244;
    padding: 2px;
    spacing: 2px;
}

QToolBar::separator {
    width: 1px;
    background-color: #313244;
    margin: 4px 2px;
}

QToolButton {
    background-color: transparent;
    border: none;
    border-radius: 4px;
    padding: 4px 8px;
    color: #CDD6F4;
}

QToolButton:hover {
    background-color: #313244;
}

QToolButton:pressed {
    background-color: #45475A;
}

QToolButton:checked {
    background-color: #45475A;
    color: #89B4FA;
}

/* ─── Status Bar ─────────────────────────────────────────── */
QStatusBar {
    background-color: #181825;
    border-top: 1px solid #313244;
    color: #A6ADC8;
    padding: 0 4px;
}

QStatusBar::item {
    border: none;
}

/* ─── Dock Widgets ───────────────────────────────────────── */
QDockWidget {
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
}

QDockWidget::title {
    background-color: #181825;
    padding: 6px 8px;
    border-bottom: 1px solid #313244;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    color: #A6ADC8;
}

QDockWidget::close-button,
QDockWidget::float-button {
    border: none;
    background: transparent;
    padding: 2px;
    border-radius: 3px;
}

QDockWidget::close-button:hover,
QDockWidget::float-button:hover {
    background: #313244;
}

/* ─── Splitter ───────────────────────────────────────────── */
QSplitter::handle {
    background-color: #313244;
}

QSplitter::handle:horizontal { width: 1px; }
QSplitter::handle:vertical   { height: 1px; }

QSplitter::handle:hover {
    background-color: #89B4FA;
}

/* ─── Tab Widget (editor tabs) ───────────────────────────── */
QTabWidget::pane {
    border: none;
    background-color: #1E1E2E;
}

QTabBar {
    background-color: #181825;
}

QTabBar::tab {
    background-color: #181825;
    color: #A6ADC8;
    padding: 6px 16px;
    border-right: 1px solid #313244;
    min-width: 80px;
    max-width: 200px;
}

QTabBar::tab:selected {
    background-color: #1E1E2E;
    color: #CDD6F4;
    border-top: 2px solid #89B4FA;
}

QTabBar::tab:hover:!selected {
    background-color: #252535;
    color: #CDD6F4;
}

QTabBar::tab:middle:selected {
    background-color: #1E1E2E;
}

QTabBar::close-button {
    image: none;
    subcontrol-position: right;
    padding: 0 2px;
}

/* ─── Scroll Bars ────────────────────────────────────────── */
QScrollBar:vertical {
    background-color: #1E1E2E;
    width: 10px;
    border: none;
}

QScrollBar::handle:vertical {
    background-color: #45475A;
    border-radius: 5px;
    min-height: 20px;
    margin: 2px;
}

QScrollBar::handle:vertical:hover {
    background-color: #585B70;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0;
    border: none;
}

QScrollBar:horizontal {
    background-color: #1E1E2E;
    height: 10px;
    border: none;
}

QScrollBar::handle:horizontal {
    background-color: #45475A;
    border-radius: 5px;
    min-width: 20px;
    margin: 2px;
}

QScrollBar::handle:horizontal:hover {
    background-color: #585B70;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {
    width: 0;
    border: none;
}

/* ─── Tree View (file explorer) ──────────────────────────── */
QTreeView {
    background-color: #181825;
    border: none;
    color: #CDD6F4;
    show-decoration-selected: 1;
    outline: none;
}

QTreeView::item {
    padding: 2px 4px;
    border-radius: 3px;
}

QTreeView::item:hover {
    background-color: #252535;
}

QTreeView::item:selected {
    background-color: #313244;
    color: #CDD6F4;
}

QTreeView::branch {
    background-color: #181825;
}

QTreeView::branch:has-children:!has-siblings:closed,
QTreeView::branch:closed:has-children:has-siblings {
    image: url(none);
}

/* ─── List View ──────────────────────────────────────────── */
QListView {
    background-color: #1E1E2E;
    border: none;
    color: #CDD6F4;
    outline: none;
}

QListView::item {
    padding: 3px 6px;
    border-radius: 3px;
}

QListView::item:hover {
    background-color: #313244;
}

QListView::item:selected {
    background-color: #45475A;
}

/* ─── Text Edit / Plain Text Edit ────────────────────────── */
QPlainTextEdit, QTextEdit {
    background-color: #1E1E2E;
    color: #CDD6F4;
    border: none;
    selection-background-color: #3A3A5E;
    selection-color: #CDD6F4;
}

/* ─── Line Edit ──────────────────────────────────────────── */
QLineEdit {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 5px;
    color: #CDD6F4;
    padding: 4px 8px;
    selection-background-color: #45475A;
}

QLineEdit:focus {
    border-color: #89B4FA;
}

QLineEdit:disabled {
    color: #585B70;
    background-color: #181825;
}

/* ─── Push Button ────────────────────────────────────────── */
QPushButton {
    background-color: #313244;
    border: 1px solid #45475A;
    border-radius: 5px;
    color: #CDD6F4;
    padding: 5px 14px;
    font-weight: 500;
}

QPushButton:hover {
    background-color: #45475A;
    border-color: #585B70;
}

QPushButton:pressed {
    background-color: #585B70;
}

QPushButton:disabled {
    color: #585B70;
    background-color: #252535;
    border-color: #313244;
}

QPushButton#primaryButton {
    background-color: #89B4FA;
    border-color: #89B4FA;
    color: #1E1E2E;
    font-weight: 600;
}

QPushButton#primaryButton:hover {
    background-color: #B4BEFE;
    border-color: #B4BEFE;
}

/* ─── Combo Box ──────────────────────────────────────────── */
QComboBox {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 5px;
    color: #CDD6F4;
    padding: 4px 8px;
    min-width: 80px;
}

QComboBox:hover { border-color: #45475A; }
QComboBox:focus { border-color: #89B4FA; }

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #1E1E2E;
    border: 1px solid #313244;
    color: #CDD6F4;
    selection-background-color: #45475A;
    outline: none;
}

/* ─── Spin Box ───────────────────────────────────────────── */
QSpinBox, QDoubleSpinBox {
    background-color: #181825;
    border: 1px solid #313244;
    border-radius: 5px;
    color: #CDD6F4;
    padding: 4px 8px;
}

QSpinBox:focus, QDoubleSpinBox:focus { border-color: #89B4FA; }

/* ─── Check Box ──────────────────────────────────────────── */
QCheckBox {
    color: #CDD6F4;
    spacing: 8px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #45475A;
    border-radius: 3px;
    background-color: #181825;
}

QCheckBox::indicator:hover { border-color: #89B4FA; }

QCheckBox::indicator:checked {
    background-color: #89B4FA;
    border-color: #89B4FA;
}

/* ─── Group Box ──────────────────────────────────────────── */
QGroupBox {
    border: 1px solid #313244;
    border-radius: 6px;
    margin-top: 16px;
    padding: 8px;
    color: #A6ADC8;
    font-weight: 600;
    font-size: 11px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 0 6px;
    left: 10px;
}

/* ─── Tooltip ────────────────────────────────────────────── */
QToolTip {
    background-color: #313244;
    border: 1px solid #45475A;
    border-radius: 5px;
    color: #CDD6F4;
    padding: 4px 8px;
}

/* ─── Progress Bar ───────────────────────────────────────── */
QProgressBar {
    background-color: #313244;
    border: none;
    border-radius: 4px;
    height: 6px;
    text-align: center;
    color: transparent;
}

QProgressBar::chunk {
    background-color: #89B4FA;
    border-radius: 4px;
}

/* ─── Header (table/tree) ────────────────────────────────── */
QHeaderView::section {
    background-color: #181825;
    border: none;
    border-right: 1px solid #313244;
    border-bottom: 1px solid #313244;
    color: #A6ADC8;
    padding: 4px 8px;
    font-weight: 600;
    font-size: 11px;
}

/* ─── Table ──────────────────────────────────────────────── */
QTableView, QTableWidget {
    background-color: #1E1E2E;
    gridline-color: #313244;
    color: #CDD6F4;
    border: none;
    outline: none;
}

QTableView::item:selected {
    background-color: #45475A;
}

/* ─── Input panel / search bar ───────────────────────────── */
QWidget#searchBar {
    background-color: #181825;
    border-bottom: 1px solid #313244;
    padding: 4px;
}

/* ─── Notification / info banner ────────────────────────────*/
QLabel#infoBanner {
    background-color: #1C3054;
    border: 1px solid #89B4FA;
    border-radius: 5px;
    color: #89B4FA;
    padding: 6px 12px;
}

QLabel#warnBanner {
    background-color: #2C2000;
    border: 1px solid #FFCB6B;
    border-radius: 5px;
    color: #FFCB6B;
    padding: 6px 12px;
}

QLabel#errorBanner {
    background-color: #2C0014;
    border: 1px solid #FF5370;
    border-radius: 5px;
    color: #FF5370;
    padding: 6px 12px;
}
"""


def apply_dark_theme(app) -> None:  # type: ignore[type-arg]
    """Apply Viper Dark to a QApplication instance."""
    app.setStyleSheet(VIPER_DARK_QSS)
