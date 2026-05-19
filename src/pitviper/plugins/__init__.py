from pitviper.plugins.api import (


    PluginManager,
    PluginAPI,
    PluginSandbox,
    PluginManifest
)

"""
Plugin system (M3 deliverable - FR-179 to FR-198).
Local-only distribution: pip install or local directories.
No marketplace, no accounts, no payment processing.
"""


__all__ = ["PluginManager", "PluginAPI", "PluginSandbox", "PluginManifest"]
