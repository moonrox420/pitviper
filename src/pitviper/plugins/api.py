"""
Plugin system (FR-179 to FR-198, M3).
Local-only distribution: pip install or local directories.
No marketplace, no accounts, no payment processing.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass
from importlib import import_module
import json
import sys


@dataclass
class PluginManifest:
    """Plugin metadata (FR-180)."""

    name: str
    version: str
    plugin_id: str
    entry_point: str
    api_version: str
    author: str = "Unknown"
    description: str = ""
    dependencies: List[str] = None

    def __post_init__(self):
        if self.dependencies is None:
            self.dependencies = []


class PluginAPI:
    """
    Public plugin API (FR-182 to FR-197).
    Stable, versioned, published to third parties.
    """

    def __init__(self, ide_instance: Any) -> None:
        """Initialize plugin API with IDE reference."""
        self.ide = ide_instance
        self._event_listeners: Dict[str, List[Callable]] = {}

    def register_command(
        self, command_id: str, callback: Callable, label: str = ""
    ) -> None:
        """Register command (FR-182)."""
        # Command would be added to IDE's command palette
        pass

    def register_menu_item(self, menu_path: str, label: str, command_id: str) -> None:
        """Register menu item (FR-183)."""
        # Menu item would be added to IDE menus
        pass

    def register_keybinding(self, keybinding: str, command_id: str) -> None:
        """Register keyboard shortcut (FR-190)."""
        # Keybinding would be added to IDE
        pass

    def on(self, event_name: str, callback: Callable) -> None:
        """Register event listener (FR-182)."""
        if event_name not in self._event_listeners:
            self._event_listeners[event_name] = []
        self._event_listeners[event_name].append(callback)

    def emit(self, event_name: str, *args: Any, **kwargs: Any) -> None:
        """Emit event (FR-193)."""
        if event_name in self._event_listeners:
            for callback in self._event_listeners[event_name]:
                try:
                    callback(*args, **kwargs)
                except Exception as e:
                    print(f"Plugin event error: {e}")

    def get_setting(self, key: str) -> Any:
        """Get plugin setting (FR-184)."""
        return self.ide.settings_repo.get(f"plugins.{key}")

    def set_setting(self, key: str, value: Any) -> None:
        """Set plugin setting (FR-184)."""
        self.ide.settings_repo.set(f"plugins.{key}", value)

    def show_message(self, message: str, msg_type: str = "info") -> None:
        """Show user message."""
        # Would display in status bar or dialog
        print(f"[{msg_type}] {message}")


class PluginSandbox:
    """Plugin sandboxing and resource limits (FR-181)."""

    def __init__(self, plugin_name: str) -> None:
        """Initialize plugin sandbox."""
        self.plugin_name = plugin_name
        self.cpu_limit = None
        self.memory_limit_mb = 256
        self.file_access_allowed = []

    def enforce_limits(self) -> None:
        """Enforce resource limits on plugin."""
        # In production, would use resource module or systemd
        pass

    def allow_file_access(self, path: Path) -> None:
        """Allow plugin to access file/directory."""
        self.file_access_allowed.append(path)

    def check_file_access(self, path: Path) -> bool:
        """Check if plugin can access file."""
        for allowed in self.file_access_allowed:
            if path.is_relative_to(allowed):
                return True
        return False


class PluginManager:
    """Manage plugin lifecycle (FR-179, FR-185)."""

    def __init__(self, plugins_dir: Path, ide_instance: Any) -> None:
        """Initialize plugin manager."""
        self.plugins_dir = plugins_dir
        self.ide = ide_instance
        self.plugins: Dict[str, Any] = {}
        self.manifests: Dict[str, PluginManifest] = {}
        self.api = PluginAPI(ide_instance)

    def discover_plugins(self) -> List[PluginManifest]:
        """Discover plugins from local directories and pip packages (FR-179)."""
        manifests = []

        # Local plugin directories
        if self.plugins_dir.exists():
            for plugin_dir in self.plugins_dir.iterdir():
                if plugin_dir.is_dir():
                    manifest_path = plugin_dir / "manifest.json"
                    if manifest_path.exists():
                        try:
                            with open(manifest_path) as f:
                                data = json.load(f)
                                manifest = PluginManifest(**data)
                                manifests.append(manifest)
                        except Exception:
                            pass

        # Pip-installed packages with pitviper-plugin- prefix
        import pkg_resources

        for dist in pkg_resources.working_set:
            if dist.project_name.startswith("pitviper-plugin-"):
                try:
                    # Would load manifest from installed package
                    pass
                except Exception:
                    pass

        return manifests

    def load_plugin(self, manifest: PluginManifest) -> bool:
        """Load plugin (FR-179, FR-185)."""
        try:
            # Import plugin module
            module = import_module(manifest.entry_point)

            # Call plugin's activate function if exists
            if hasattr(module, "activate"):
                module.activate(self.api)

            self.plugins[manifest.plugin_id] = module
            self.manifests[manifest.plugin_id] = manifest
            return True
        except Exception as e:
            print(f"Failed to load plugin {manifest.name}: {e}")
            return False

    def unload_plugin(self, plugin_id: str) -> bool:
        """Unload plugin (FR-185)."""
        try:
            if plugin_id in self.plugins:
                module = self.plugins[plugin_id]
                if hasattr(module, "deactivate"):
                    module.deactivate()
                del self.plugins[plugin_id]
                return True
        except Exception as e:
            print(f"Failed to unload plugin: {e}")
        return False

    def load_all_plugins(self) -> int:
        """Load all discovered plugins."""
        manifests = self.discover_plugins()
        loaded = 0
        for manifest in manifests:
            if self.load_plugin(manifest):
                loaded += 1
        return loaded

    def get_plugins(self) -> List[Dict[str, Any]]:
        """Get list of loaded plugins (FR-187)."""
        return [
            {
                "id": pid,
                "name": self.manifests[pid].name,
                "version": self.manifests[pid].version,
                "enabled": True,
            }
            for pid in self.plugins
        ]
