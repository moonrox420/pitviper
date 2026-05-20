"""
pitviper.core.settings
~~~~~~~~~~~~~~~~~~~~~~
Application-level settings backed by a TOML file.
Handles defaults, validation, and live reload.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import tomli_w

if sys.version_info >= (3, 11):
    import tomllib
else:
    try:
        import tomli as tomllib  # type: ignore[import-not-found,no-redef]
    except ImportError as exc:
        raise RuntimeError(
            "tomli is required for Python < 3.11. Install: pip install tomli"
        ) from exc


# ---------------------------------------------------------------------------
# Default settings tree
# ---------------------------------------------------------------------------

_DEFAULTS: dict[str, Any] = {
    "editor": {
        "font_family": "Cascadia Code, JetBrains Mono, Fira Code, Consolas, monospace",
        "font_size": 13,
        "tab_size": 4,
        "use_spaces": True,
        "word_wrap": False,
        "show_whitespace": False,
        "show_line_numbers": True,
        "show_minimap": True,
        "highlight_current_line": True,
        "highlight_matching_brackets": True,
        "auto_close_brackets": True,
        "auto_indent": True,
        "trim_trailing_whitespace": True,
        "insert_final_newline": True,
        "scroll_beyond_last_line": True,
        "line_ending": "lf",           # "lf" | "crlf"
        "encoding": "utf-8",
    },
    "appearance": {
        "theme": "viper-dark",
        "icon_pack": "default",
        "ui_font_size": 12,
        "show_status_bar": True,
        "show_breadcrumbs": True,
        "show_activity_bar": True,
        "compact_mode": False,
        "reduced_motion": False,
    },
    "terminal": {
        "shell": "",                   # empty = auto-detect
        "font_family": "Cascadia Code, JetBrains Mono, Consolas, monospace",
        "font_size": 13,
        "scrollback_lines": 10000,
        "cursor_style": "block",       # "block" | "underline" | "bar"
    },
    "lsp": {
        "enabled": True,
        "pylsp_path": "",             # empty = auto-detect from venv/PATH
        "completion_trigger_characters": [".", "(", "["],
        "signature_help_trigger_characters": ["(", ","],
        "hover_delay_ms": 300,
        "diagnostics_delay_ms": 500,
        "max_completions": 50,
    },
    "git": {
        "enabled": True,
        "auto_fetch": False,
        "fetch_interval_minutes": 15,
        "show_inline_blame": False,
        "use_system_git_credential": True,
    },
    "ai": {
        # PRD fix: local-only by default. Cloud requires explicit opt-in.
        "enabled": False,
        "provider": "ollama",          # "ollama" | "openai" | "anthropic" | "custom"
        "model": "codellama:7b",
        "base_url": "http://localhost:11434",
        "api_key": "",                 # Only used for cloud providers
        "inline_completion": False,
        "context_window": 4096,
        "temperature": 0.1,
        "send_telemetry": False,       # Hard default: no telemetry
    },
    "keybindings": {
        "profile": "default",          # "default" | "vscode" | "vim" | "emacs"
    },
    "autosave": {
        "enabled": True,
        "interval_seconds": 30,
        "on_focus_lost": True,
    },
    "session": {
        "restore_on_launch": True,
        "remember_open_files": True,
    },
    "privacy": {
        "telemetry": False,
        "error_reporting": False,
        "usage_statistics": False,
    },
}


# ---------------------------------------------------------------------------
# Settings class
# ---------------------------------------------------------------------------

class Settings:
    """
    Application settings with TOML persistence.

    Supports dot-notation access: settings.get("editor.font_size")
    Changes are persisted automatically via save().
    """

    def __init__(self, config_path: Path) -> None:
        self._path = config_path
        self._data: dict[str, Any] = {}
        self._load()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get(self, key: str, default: Any = None) -> Any:
        """Retrieve a value using dot-notation key path."""
        parts = key.split(".")
        node: Any = self._data
        for part in parts:
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def set(self, key: str, value: Any) -> None:
        """Set a value using dot-notation key path and persist immediately."""
        parts = key.split(".")
        node = self._data
        for part in parts[:-1]:
            if part not in node or not isinstance(node[part], dict):
                node[part] = {}
            node = node[part]
        node[parts[-1]] = value
        self.save()

    def save(self) -> None:
        """Write current settings to disk atomically."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self._path.with_suffix(".tmp")
        tmp.write_bytes(tomli_w.dumps(self._data).encode("utf-8"))
        tmp.replace(self._path)

    def reload(self) -> None:
        """Re-read settings from disk (e.g. after external edit)."""
        self._load()

    def reset_to_defaults(self) -> None:
        """Restore all settings to factory defaults."""
        import copy
        self._data = copy.deepcopy(_DEFAULTS)
        self.save()

    def as_dict(self) -> dict[str, Any]:
        import copy
        return copy.deepcopy(self._data)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _load(self) -> None:
        import copy
        base = copy.deepcopy(_DEFAULTS)

        if self._path.exists():
            try:
                raw = tomllib.loads(self._path.read_text(encoding="utf-8"))
                self._data = _deep_merge(base, raw)
            except Exception:
                # Corrupt settings — fall back to defaults, keep file for recovery
                self._data = base
        else:
            self._data = base


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge override into base, returning a new dict."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


# ---------------------------------------------------------------------------
# Global settings singleton (lazily initialised by the Application)
# ---------------------------------------------------------------------------

_settings_instance: Settings | None = None


def get_settings() -> Settings:
    if _settings_instance is None:
        raise RuntimeError("Settings not initialised. Call init_settings() first.")
    return _settings_instance


def init_settings(config_path: Path) -> Settings:
    global _settings_instance
    _settings_instance = Settings(config_path)
    return _settings_instance
