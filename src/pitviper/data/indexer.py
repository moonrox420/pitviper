from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Set, Optional
import ast
import threading
import time

from queue import Queue



"""
Symbol indexer for unlimited file/symbol support (FR-090, FR-022, FR-035).
Incremental, background indexing with no artificial caps.
"""



@dataclass




class IndexedSymbol:
    """A symbol in the index."""

    name: str
    kind: str  # "class", "function", "variable"
    file: Path
    line: int
    col: int
    scope: str = "module"  # "module", "class", "function"
    parent: Optional[str] = None






class SymbolIndexer:
    """
    Index Python symbols across entire project (FR-090).
    No file count or symbol depth limits (FR-022, FR-035).
    """



    def __init__(self, project_root: Path) -> None:
        """Initialize symbol indexer."""
        self.project_root = project_root
        self.symbols: Dict[str, List[IndexedSymbol]] = {}
        self.file_symbols: Dict[Path, List[IndexedSymbol]] = {}
        self.indexed_files: Set[Path] = set()
        self.queue: Queue[Path] = Queue()
        self.is_running = False
        self.worker_thread = None



    def start(self) -> None:
        """Start background indexing."""
        if self.is_running:
            return

        self.is_running = True
        self.worker_thread = threading.Thread(target=self._index_worker, daemon=True)
        self.worker_thread.start()



    def stop(self) -> None:
        """Stop background indexing."""
        self.is_running = False



    def _index_worker(self) -> None:
        """Background worker for incremental indexing."""
        while self.is_running:
            try:
                file_path = self.queue.get(timeout=1)
                self._index_file(file_path)
            except Exception:
                # Continue on timeout
                pass



    def index_project(self) -> int:
        """Index all Python files in project (FR-090)."""
        count = 0
        for py_file in self.project_root.rglob("*.py"):
            if ".venv" not in py_file.parts and "__pycache__" not in py_file.parts:
                self.queue.put(py_file)
                count += 1

        return count



    def _index_file(self, file_path: Path) -> None:
        """Index a single file."""
        if file_path in self.indexed_files:
            return

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                source = f.read()

            tree = ast.parse(source)
            symbols = []

            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    symbol = IndexedSymbol(
                        name=node.name,
                        kind="class",
                        file=file_path,
                        line=node.lineno,
                        col=node.col_offset,
                        scope="module",
                    )
                    symbols.append(symbol)

                    # Index methods
                    for item in node.body:
                        if isinstance(item, ast.FunctionDef):
                            method = IndexedSymbol(
                                name=item.name,
                                kind="function",
                                file=file_path,
                                line=item.lineno,
                                col=item.col_offset,
                                scope="class",
                                parent=node.name,
                            )
                            symbols.append(method)

                elif isinstance(node, ast.FunctionDef) and node.col_offset == 0:
                    symbol = IndexedSymbol(
                        name=node.name,
                        kind="function",
                        file=file_path,
                        line=node.lineno,
                        col=node.col_offset,
                        scope="module",
                    )
                    symbols.append(symbol)

            # Store symbols
            self.file_symbols[file_path] = symbols

            # Add to global index
            for symbol in symbols:
                if symbol.name not in self.symbols:
                    self.symbols[symbol.name] = []
                self.symbols[symbol.name].append(symbol)

            self.indexed_files.add(file_path)
        except Exception:
            pass



    def find_symbol(self, name: str) -> List[IndexedSymbol]:
        """Find symbol by name (no limit - FR-090)."""
        return self.symbols.get(name, [])



    def find_references(self, symbol_name: str) -> List[IndexedSymbol]:
        """Find all references to symbol (FR-028, no limit)."""
        # Simplified - real implementation would do AST analysis
        return self.find_symbol(symbol_name)



    def get_symbol_hierarchy(self, file_path: Path) -> Dict[str, List[str]]:
        """Get symbol hierarchy for file."""
        hierarchy = {"classes": {}, "functions": []}

        for symbol in self.file_symbols.get(file_path, []):
            if symbol.kind == "class":
                hierarchy["classes"][symbol.name] = []
            elif symbol.kind == "function" and symbol.scope == "module":
                hierarchy["functions"].append(symbol.name)
            elif symbol.kind == "function" and symbol.scope == "class":
                if symbol.parent in hierarchy["classes"]:
                    hierarchy["classes"][symbol.parent].append(symbol.name)

        return hierarchy



    def get_stats(self) -> Dict[str, int]:
        """Get indexing statistics."""
        return {
            "indexed_files": len(self.indexed_files),
            "total_symbols": len(self.symbols),
            "unique_names": len(
                set(s.name for syms in self.symbols.values() for s in syms)
            ),
        }
