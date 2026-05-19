from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum, auto
from pathlib import Path
from typing import Any, Optional


"""
Core domain models representing the fundamental concepts in PitViper.
No Qt, No external dependencies.
"""







class ProjectType(Enum):
    """Project template types (FR-085)."""

    BLANK = auto()
    DJANGO = auto()
    FASTAPI = auto()
    FLASK = auto()
    CLI = auto()
    PYGAME = auto()
    ML = auto()
    AUTOMATION = auto()






class FileType(Enum):
    """File type classification."""

    PYTHON = auto()
    TEXT = auto()
    BINARY = auto()
    JSON = auto()
    YAML = auto()
    TOML = auto()
    MARKDOWN = auto()
    UNKNOWN = auto()






class DiagnosticSeverity(Enum):
    """LSP diagnostic severity levels."""

    ERROR = 1
    WARNING = 2
    INFORMATION = 3
    HINT = 4


@dataclass




class Position:
    """LSP-compatible position (line, character)."""

    line: int
    character: int



    def __post_init__(self) -> None:
        if self.line < 0 or self.character < 0:
            raise ValueError("Line and character must be non-negative")


@dataclass




class Range:
    """LSP-compatible range (start, end)."""

    start: Position
    end: Position


@dataclass




class DiagnosticMessage:
    """A diagnostic message from LSP or static analysis (FR-026)."""

    range: Range
    message: str
    severity: DiagnosticSeverity
    source: str
    code: Optional[str] = None
    related_information: Optional[list[str]] = None


@dataclass




class Symbol:
    """A code symbol (class, function, variable) in the project (FR-089)."""

    name: str
    kind: str  # "Class", "Function", "Variable", etc.
    file_path: Path
    range: Range
    documentation: Optional[str] = None
    children: list["Symbol"] = field(default_factory=list)


@dataclass




class ProjectFile:
    """Represents a file in a project."""

    path: Path
    file_type: FileType
    size_bytes: int
    last_modified: datetime
    content_hash: Optional[str] = None
    is_modified: bool = False
    diagnostics: list[DiagnosticMessage] = field(default_factory=list)


@dataclass




class Project:
    """Represents an open project (FR-084, FR-091)."""

    root_path: Path
    name: str
    python_interpreter: Optional[Path] = None
    files: dict[Path, ProjectFile] = field(default_factory=dict)
    symbol_index: dict[str, list[Symbol]] = field(default_factory=dict)
    settings: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)

    @property


    def file_count(self) -> int:
        """Total files in project (no limit - FR-090)."""
        return len(self.files)

    @property


    def total_size_mb(self) -> float:
        """Total project size in MB."""
        return sum(f.size_bytes for f in self.files.values()) / (1024 * 1024)


@dataclass




class EditorState:
    """State of the editor viewport."""

    file_path: Optional[Path] = None
    cursor_position: Position = field(default_factory=lambda: Position(0, 0))
    selection_start: Optional[Position] = None
    selection_end: Optional[Position] = None
    scroll_offset: int = 0
    viewport_height: int = 0


@dataclass




class DebugSession:
    """Active debug session state (FR-045 - FR-066)."""

    session_id: str
    process_id: Optional[int] = None
    is_running: bool = False
    current_file: Optional[Path] = None
    current_line: int = 0
    call_stack: list[str] = field(default_factory=list)
    variables: dict[str, Any] = field(default_factory=dict)
    breakpoints: dict[Path, set[int]] = field(default_factory=dict)


@dataclass




class TerminalSession:
    """Terminal session state."""

    session_id: str
    shell: str
    working_directory: Path
    environment_vars: dict[str, str] = field(default_factory=dict)
    history: list[str] = field(default_factory=list)


@dataclass




class AIMessage:
    """A message in the AI conversation (FR-142)."""

    role: str  # "user" or "assistant"
    content: str
    timestamp: datetime = field(default_factory=datetime.now)
    token_count: Optional[int] = None


@dataclass




class AIConversation:
    """An AI conversation session - stored locally only (FR-153)."""

    conversation_id: str
    project_id: Optional[str] = None
    messages: list[AIMessage] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    model_name: Optional[str] = None
    total_tokens: int = 0


@dataclass




class Plugin:
    """Metadata for an installed plugin (FR-180)."""

    name: str
    version: str
    plugin_id: str
    entry_point: str
    api_version: str
    enabled: bool = True
    manifest_path: Optional[Path] = None


@dataclass




class Settings:
    """IDE-wide settings (local TOML only - FR-086)."""

    theme: str = "dark"
    editor_font: str = "Consolas"
    editor_font_size: int = 11
    terminal_font: str = "Consolas"
    terminal_font_size: int = 10
    auto_save_interval_ms: int = 30000
    lsp_timeout_ms: int = 5000
    enable_ai_features: bool = True
    ai_local_model_only: bool = True  # CRITICAL: Default to local only
    ai_model: Optional[str] = None
    ai_api_endpoint: Optional[str] = None  # Opt-in only, disabled by default
    theme_custom: Optional[str] = None
    keyboard_layout: str = "default"
    file_explorer_hidden_files: bool = False
    custom_settings: dict[str, Any] = field(default_factory=dict)
