from dataclasses import dataclass
from pathlib import Path
from typing import Optional
import ast



"""
Python code parser using AST (FR-089: Symbol outline).
Extracts classes, functions, and their structure.
"""



@dataclass






class CodeSymbol:
    """A code symbol (class, function, etc.)."""

    name: str
    type: str  # "class", "function", "method"
    line: int
    col: int
    docstring: Optional[str] = None
    children: list["CodeSymbol"] | None = None








class PythonParser:
    """Parse Python files for code structure (FR-089, FR-090)."""

    @staticmethod



    def parse_file(file_path: Path) -> list[CodeSymbol]:
        """Parse Python file and extract symbols."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                source = f.read()

            tree = ast.parse(source)
            symbols = []

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    symbol = CodeSymbol(
                        name=node.name,
                        type="class",
                        line=node.lineno,
                        col=node.col_offset,
                        docstring=ast.get_docstring(node),
                        children=[],
                    )
                    # Get methods
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            method = CodeSymbol(
                                name=item.name,
                                type="method",
                                line=item.lineno,
                                col=item.col_offset,
                                docstring=ast.get_docstring(item),
                            )
                            symbol.children.append(method)
                    symbols.append(symbol)

                elif isinstance(node, ast.FunctionDef) and node.col_offset == 0:
                    symbol = CodeSymbol(
                        name=node.name,
                        type="function",
                        line=node.lineno,
                        col=node.col_offset,
                        docstring=ast.get_docstring(node),
                    )
                    symbols.append(symbol)

            return symbols
        except Exception:
            return []

    @staticmethod



    def get_completion_context(source: str, line: int, col: int) -> dict:
        """Get context for code completion at position."""
        try:
            tree = ast.parse(source)
            # Find relevant node at position
            for node in ast.walk(tree):
                if hasattr(node, "lineno") and node.lineno == line:
                    return {
                        "node_type": type(node).__name__,
                        "line": line,
                        "col": col,
                    }
            return {"line": line, "col": col}
        except Exception:
            return {"line": line, "col": col}
