"""
Project-wide search engine (FR-012, FR-097).
No file count or result count limits.
Regex support, streaming results.
"""

import re
from pathlib import Path
from typing import Iterator, Tuple, List
from dataclasses import dataclass


@dataclass
class SearchResult:
    """A search result."""

    file: Path
    line: int
    col: int
    text: str
    context: str = ""


class ProjectSearch:
    """Project-wide search (FR-012, FR-097, FR-015)."""

    def __init__(self, project_root: Path) -> None:
        """Initialize search."""
        self.project_root = project_root

    def search_text(
        self,
        pattern: str,
        use_regex: bool = False,
        match_case: bool = False,
        include_pattern: str = "*.py",
    ) -> Iterator[SearchResult]:
        """
        Search for text in project (FR-012, FR-097).
        Streams results - no memory limit.
        """
        # Compile regex if needed
        if use_regex:
            try:
                flags = 0 if match_case else re.IGNORECASE
                regex = re.compile(pattern, flags)
            except Exception:
                return
        else:
            # Escape special chars for literal search
            pattern = re.escape(pattern)
            flags = 0 if match_case else re.IGNORECASE
            regex = re.compile(pattern, flags)

        # Search files (no limit)
        for file_path in self.project_root.rglob(include_pattern):
            if ".venv" in file_path.parts or "__pycache__" in file_path.parts:
                continue

            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    for line_num, line in enumerate(f, 1):
                        for match in regex.finditer(line):
                            yield SearchResult(
                                file=file_path,
                                line=line_num,
                                col=match.start(),
                                text=match.group(),
                                context=line.strip(),
                            )
            except Exception:
                continue

    def replace_text(
        self,
        pattern: str,
        replacement: str,
        use_regex: bool = False,
        match_case: bool = False,
    ) -> int:
        """
        Replace text in project (FR-012).
        Returns count of replacements made.
        """
        replaced_count = 0

        if use_regex:
            try:
                flags = 0 if match_case else re.IGNORECASE
                regex = re.compile(pattern, flags)
            except Exception:
                return 0
        else:
            pattern = re.escape(pattern)
            flags = 0 if match_case else re.IGNORECASE
            regex = re.compile(pattern, flags)

        for file_path in self.project_root.rglob("*.py"):
            if ".venv" in file_path.parts or "__pycache__" in file_path.parts:
                continue

            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()

                new_content = regex.sub(replacement, content)

                if new_content != content:
                    with open(file_path, "w", encoding="utf-8") as f:
                        f.write(new_content)

                    replaced_count += len(regex.findall(content))
            except Exception:
                continue

        return replaced_count

    def search_symbols(self, query: str, indexer: any) -> List[str]:
        """Search for symbols using index."""
        results = []
        query_lower = query.lower()

        for symbol_name, symbols in indexer.symbols.items():
            if query_lower in symbol_name.lower():
                for symbol in symbols:
                    results.append(f"{symbol.file}:{symbol.line} - {symbol.name}")

        return results[:100]  # Return first 100 (streaming in UI)
