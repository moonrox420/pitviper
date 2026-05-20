"""
pitviper.core.models
~~~~~~~~~~~~~~~~~~~~
Pure domain models. No Qt. No external dependencies.
These are the canonical data structures for the entire application.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum, auto
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Enumerations
# ---------------------------------------------------------------------------

class DiagnosticSeverity(Enum):
    ERROR = 1
    WARNING = 2
    INFORMATION = 3
    HINT = 4


class FileStatus(Enum):
    """Git working-tree status for a file."""
    UNTRACKED = auto()
    MODIFIED = auto()
    STAGED = auto()
    STAGED_MODIFIED = auto()
    DELETED = auto()
    RENAMED = auto()
    CLEAN = auto()
    IGNORED = auto()
    CONFLICT = auto()


class BreakpointType(Enum):
    LINE = auto()
    CONDITIONAL = auto()
    LOGPOINT = auto()
    EXCEPTION = auto()


class RunMode(Enum):
    NORMAL = auto()
    DEBUG = auto()
    PROFILE = auto()
    TEST = auto()


# ---------------------------------------------------------------------------
# Position & Range
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class Position:
    """Zero-indexed line and character position (LSP convention)."""
    line: int
    character: int

    def to_tuple(self) -> tuple[int, int]:
        return (self.line, self.character)


@dataclass(frozen=True, slots=True)
class Range:
    start: Position
    end: Position

    def contains(self, pos: Position) -> bool:
        if pos.line < self.start.line or pos.line > self.end.line:
            return False
        if pos.line == self.start.line and pos.character < self.start.character:
            return False
        if pos.line == self.end.line and pos.character > self.end.character:
            return False
        return True


# ---------------------------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class DiagnosticMessage:
    """A single diagnostic (error/warning/hint) from LSP or a linter."""
    file_path: Path
    range: Range
    severity: DiagnosticSeverity
    message: str
    source: str                         # e.g. "pylsp", "ruff", "mypy"
    code: str | None = None
    related_information: list[Any] = field(default_factory=list)

    @property
    def line(self) -> int:
        return self.range.start.line

    @property
    def column(self) -> int:
        return self.range.start.character


# ---------------------------------------------------------------------------
# Symbols
# ---------------------------------------------------------------------------

class SymbolKind(Enum):
    FILE = 1
    MODULE = 2
    NAMESPACE = 3
    PACKAGE = 4
    CLASS = 5
    METHOD = 6
    PROPERTY = 7
    FIELD = 8
    CONSTRUCTOR = 9
    ENUM = 10
    INTERFACE = 11
    FUNCTION = 12
    VARIABLE = 13
    CONSTANT = 14
    STRING = 15
    NUMBER = 16
    BOOLEAN = 17
    ARRAY = 18


@dataclass(slots=True)
class Symbol:
    name: str
    kind: SymbolKind
    range: Range
    file_path: Path
    detail: str = ""
    children: list[Symbol] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Completion items
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class CompletionItem:
    label: str
    kind: int                           # LSP CompletionItemKind
    detail: str = ""
    documentation: str = ""
    insert_text: str = ""
    sort_text: str = ""


# ---------------------------------------------------------------------------
# Editor state
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Cursor:
    line: int
    column: int
    anchor_line: int | None = None
    anchor_column: int | None = None

    @property
    def has_selection(self) -> bool:
        return self.anchor_line is not None


@dataclass
class EditorDocument:
    """Represents an open file in the editor."""
    path: Path
    content: str
    language_id: str = "python"
    encoding: str = "utf-8"
    line_ending: str = "\n"            # "\n" or "\r\n"
    is_modified: bool = False
    is_readonly: bool = False
    version: int = 1                   # LSP document version counter
    last_saved: float = field(default_factory=time.time)
    git_status: FileStatus = FileStatus.CLEAN

    def increment_version(self) -> int:
        self.version += 1
        return self.version


# ---------------------------------------------------------------------------
# Breakpoints
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class Breakpoint:
    id: int
    file_path: Path
    line: int                          # 1-indexed
    bp_type: BreakpointType = BreakpointType.LINE
    condition: str = ""
    log_message: str = ""
    enabled: bool = True
    hit_count: int = 0


# ---------------------------------------------------------------------------
# Debug state
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class StackFrame:
    id: int
    name: str
    file_path: Path
    line: int
    column: int
    source: str = ""


@dataclass(slots=True)
class Thread:
    id: int
    name: str
    is_stopped: bool = False
    stop_reason: str = ""


# ---------------------------------------------------------------------------
# Project
# ---------------------------------------------------------------------------

@dataclass
class ProjectSettings:
    """Per-project configuration — stored in .pitviper/project.toml."""
    python_interpreter: str = ""        # path to python executable
    env_vars: dict[str, str] = field(default_factory=dict)
    run_configs: list[dict[str, Any]] = field(default_factory=list)
    lsp_config: dict[str, Any] = field(default_factory=dict)
    excluded_paths: list[str] = field(default_factory=lambda: [
        "__pycache__", ".git", ".mypy_cache", ".ruff_cache",
        "*.egg-info", "dist", "build", ".venv", "venv",
    ])


@dataclass
class Project:
    """The root project entity."""
    root: Path
    name: str
    settings: ProjectSettings = field(default_factory=ProjectSettings)
    open_files: list[Path] = field(default_factory=list)
    active_file: Path | None = None

    @property
    def pitviper_dir(self) -> Path:
        return self.root / ".pitviper"

    @property
    def settings_path(self) -> Path:
        return self.pitviper_dir / "project.toml"


# ---------------------------------------------------------------------------
# Terminal session
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class TerminalSession:
    id: str
    name: str
    working_directory: Path
    shell: str
    is_active: bool = True
    env_vars: dict[str, str] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Search result
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class SearchMatch:
    file_path: Path
    line: int
    column: int
    line_text: str
    match_start: int
    match_end: int
