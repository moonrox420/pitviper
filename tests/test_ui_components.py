from pathlib import Path

import pytest

        from PySide6.QtWidgets import QApplication
        from pitviper.ui.editor import CodeEditor
        from pitviper.ui.file_tree import FileTreeWidget
        from pitviper.ui.outline import SymbolOutlineWidget
        from pitviper.ui.parser import PythonParser
        from pitviper.ui.syntax_highlighter import PythonHighlighter
        from pitviper.ui.terminal import TerminalWidget
        import sys







"""
Tests for UI components (FR-001, FR-084, FR-089, FR-067).
Note: Qt GUI tests require QApplication, run with pytest-qt.
"""









class TestCodeEditor:
    """Test code editor (FR-001, FR-002, FR-004)."""




    def test_editor_open_file(self, sample_python_file):
        """Test opening a file in editor."""

        # Create app if not exists
        app = QApplication.instance() or QApplication(sys.argv)

        editor = CodeEditor()
        success = editor.open_file(sample_python_file)

        assert success
        assert editor.current_file == sample_python_file
        assert "def hello_world" in editor.toPlainText()




    def test_editor_syntax_highlighting(self, sample_python_file):
        """Test syntax highlighter is attached."""

        app = QApplication.instance() or QApplication(sys.argv)

        editor = CodeEditor()
        editor.open_file(sample_python_file)

        # Highlighter should be attached
        assert editor.highlighter is not None
        assert isinstance(editor.highlighter, PythonHighlighter)




    def test_editor_save_file(self, temp_project_dir):
        """Test saving file."""

        app = QApplication.instance() or QApplication(sys.argv)

        test_file = temp_project_dir / "test.py"
        test_file.write_text("# Original")

        editor = CodeEditor()
        editor.open_file(test_file)
        editor.setPlainText("# Modified")
        editor.save_file()

        assert test_file.read_text() == "# Modified"








class TestFileTree:
    """Test file tree explorer (FR-084, FR-091)."""




    def test_file_tree_load_project(self, temp_project_dir):
        """Test loading project tree."""
        # Create some test files
        (temp_project_dir / "file1.py").write_text("# File 1")
        (temp_project_dir / "file2.py").write_text("# File 2")
        (temp_project_dir / "subdir").mkdir()
        (temp_project_dir / "subdir" / "file3.py").write_text("# File 3")


        app = QApplication.instance() or QApplication(sys.argv)

        tree = FileTreeWidget()
        tree.load_project(temp_project_dir)

        # Tree should have items
        assert tree.tree.topLevelItemCount() > 0








class TestSymbolOutline:
    """Test symbol outline (FR-089)."""




    def test_outline_parse_symbols(self, sample_python_file):
        """Test parsing code symbols."""

        symbols = PythonParser.parse_file(sample_python_file)

        # Should find function and class
        assert len(symbols) > 0
        names = [s.name for s in symbols]
        assert "hello_world" in names
        assert "SampleClass" in names




    def test_outline_update(self, sample_python_file):
        """Test outline widget update."""

        app = QApplication.instance() or QApplication(sys.argv)

        outline = SymbolOutlineWidget()
        outline.update_symbols(sample_python_file)

        # Tree should have items
        assert outline.tree.topLevelItemCount() > 0








class TestTerminal:
    """Test terminal widget (FR-067)."""




    def test_terminal_run_command(self):
        """Test running command in terminal."""

        app = QApplication.instance() or QApplication(sys.argv)

        terminal = TerminalWidget()
        terminal.run_command()  # Should handle empty command gracefully

        assert terminal.input.text() == ""




    def test_terminal_set_working_dir(self, temp_project_dir):
        """Test setting terminal working directory."""

        app = QApplication.instance() or QApplication(sys.argv)

        terminal = TerminalWidget()
        terminal.set_working_dir(temp_project_dir)

        assert terminal.working_dir == temp_project_dir
