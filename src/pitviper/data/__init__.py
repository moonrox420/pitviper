from pitviper.data.ai import LocalAIProvider, OptionalAPIProvider
from pitviper.data.debugger import Debugger, TestRunner
from pitviper.data.filesystem import FileRepository
from pitviper.data.git import GitRepository
from pitviper.data.indexer import SymbolIndexer
from pitviper.data.lsp import LSPClient
from pitviper.data.search import ProjectSearch
from pitviper.data.settings import SettingsRepository


"""
Data layer: repositories, service adapters, and external integrations.
All operations are local-first with zero cloud dependencies.
"""


__all__ = [
    "SettingsRepository",
    "FileRepository",
    "LSPClient",
    "LocalAIProvider",
    "OptionalAPIProvider",
    "GitRepository",
    "Debugger",
    "TestRunner",
    "SymbolIndexer",
    "ProjectSearch",
]
