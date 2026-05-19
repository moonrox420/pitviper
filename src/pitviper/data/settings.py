"""
Settings storage and persistence.
All settings stored in TOML format locally.
ZERO TELEMETRY GUARANTEE: No settings sent to remote servers.
"""

import json
from pathlib import Path
from typing import Any, Optional
import sys

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore

try:
    from tomli_w import dump as toml_dump
except ImportError:
    # Fallback: no TOML write support yet
    def toml_dump(*args: Any, **kwargs: Any) -> None:
        raise ImportError("tomli-w required for settings persistence")


class SettingsRepository:
    """
    Manages IDE settings stored in TOML format.
    All settings remain on the local machine.
    No sync, no cloud, no telemetry.
    """

    def __init__(self, config_dir: Optional[Path] = None) -> None:
        """Initialize settings repository."""
        if config_dir is None:
            # Platform-specific config directory
            if sys.platform == "win32":
                base = Path.home() / "AppData" / "Local"
            elif sys.platform == "darwin":
                base = Path.home() / "Library" / "Preferences"
            else:
                base = Path.home() / ".config"
            config_dir = base / "pitviper"

        self.config_dir = config_dir
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.settings_file = self.config_dir / "settings.toml"
        self.settings: dict[str, Any] = {}
        self._load()

    def _load(self) -> None:
        """Load settings from TOML file."""
        if self.settings_file.exists():
            try:
                with open(self.settings_file, "rb") as f:
                    loaded_settings = tomllib.load(f)
                self.settings = self._merge_dicts(
                    self._default_settings(), loaded_settings
                )
                self._enforce_security_guarantees()
            except Exception as e:
                print(f"Failed to load settings: {e}", file=sys.stderr)
                self.settings = self._default_settings()
        else:
            # Initialize with defaults
            self._set_defaults()

    def _default_settings(self) -> dict[str, Any]:
        """Return the default settings dictionary."""
        return {
            "theme": "dark",
            "editor": {
                "font": "Consolas" if sys.platform == "win32" else "Courier New",
                "font_size": 11,
                "line_height": 1.5,
                "auto_indent": True,
                "tab_width": 4,
                "use_spaces": True,
            },
            "terminal": {
                "font": "Consolas" if sys.platform == "win32" else "Courier New",
                "font_size": 10,
                "scrollback_lines": 10000,
            },
            "lsp": {
                "timeout_ms": 5000,
                "incremental_sync": True,
            },
            "ai": {
                "enabled": True,
                "local_model_only": True,  # CRITICAL: Default to local-only
                "api_endpoint": None,  # Opt-in only
                "model": None,
            },
            "security": {
                "telemetry_enabled": False,  # MANDATORY: Never enabled
                "update_check_auto": False,  # Manual only
                "plugin_verification": True,
            },
            "workspace": {
                "recent_projects": [],
                "last_open_project": None,
            },
        }

    def _set_defaults(self) -> None:
        """Set default settings."""
        self.settings = self._default_settings()

    def _merge_dicts(
        self, base: dict[str, Any], overrides: dict[str, Any]
    ) -> dict[str, Any]:
        """Merge override settings into base defaults recursively."""
        merged: dict[str, Any] = {}
        for key, value in base.items():
            if key in overrides:
                if isinstance(value, dict) and isinstance(overrides[key], dict):
                    merged[key] = self._merge_dicts(value, overrides[key])
                else:
                    merged[key] = overrides[key]
            else:
                merged[key] = value
        for key, value in overrides.items():
            if key not in merged:
                merged[key] = value
        return merged

    def _enforce_security_guarantees(self) -> None:
        """Enforce hard security guarantees regardless of user input."""
        security = self.settings.setdefault("security", {})
        security["telemetry_enabled"] = False

    def get(self, key: str, default: Any = None) -> Any:
        """Get a setting by dotted key (e.g., 'editor.font')."""
        parts = key.split(".")
        value = self.settings
        for part in parts:
            if isinstance(value, dict):
                value = value.get(part)
            else:
                return default
        return value if value is not None else default

    def set(self, key: str, value: Any) -> None:
        """Set a setting by dotted key."""
        parts = key.split(".")
        d = self.settings
        for part in parts[:-1]:
            if part not in d:
                d[part] = {}
            d = d[part]
        d[parts[-1]] = value
        self._enforce_security_guarantees()
        self.save()

    def _sanitize_for_toml(self, value: Any) -> Any:
        """Prepare settings for TOML serialization by removing unsupported values."""
        if isinstance(value, dict):
            return {
                key: self._sanitize_for_toml(sub_value)
                for key, sub_value in value.items()
                if sub_value is not None
            }
        if isinstance(value, list):
            return [self._sanitize_for_toml(item) for item in value]
        return value

    def save(self) -> None:
        """Persist settings to TOML file."""
        try:
            self._enforce_security_guarantees()
            sanitized = self._sanitize_for_toml(self.settings)
            with open(self.settings_file, "wb") as f:
                toml_dump(sanitized, f)
        except Exception as e:
            print(f"Failed to save settings: {e}", file=sys.stderr)

    def reset_to_defaults(self) -> None:
        """Reset all settings to defaults."""
        self._set_defaults()
        self.save()

    def get_all(self) -> dict[str, Any]:
        """Get all settings."""
        return self.settings.copy()
