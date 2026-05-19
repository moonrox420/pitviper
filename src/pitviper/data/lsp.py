"""
LSP client - Language Server Protocol integration (FR-023 to FR-044, M2).
Manages LSP server lifecycle and communication.
ZERO cloud - uses local LSP servers only.
"""

import json
import subprocess
import asyncio
from pathlib import Path
from typing import Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum


class LSPMessageType(Enum):
    REQUEST = "request"
    RESPONSE = "response"
    NOTIFICATION = "notification"


@dataclass
class Position:
    line: int
    character: int


@dataclass
class Range:
    start: Position
    end: Position


@dataclass
class LSPDiagnostic:
    range: Range
    message: str
    severity: int  # 1=Error, 2=Warning, 3=Information, 4=Hint
    source: str = "pylsp"


class LSPClient:
    """LSP Client for Python (FR-023 to FR-044)."""

    def __init__(self, workspace_root: Path) -> None:
        """Initialize LSP client."""
        self.workspace_root = workspace_root
        self.process: Optional[subprocess.Popen] = None
        self.message_id = 0
        self.is_initialized = False

    def start(self) -> bool:
        """Start LSP server (python-lsp-server/pylsp)."""
        try:
            # Start pylsp server on stdio
            self.process = subprocess.Popen(
                ["python", "-m", "pylsp"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )

            # Initialize
            self._send_message(
                "initialize",
                {
                    "processId": None,
                    "rootPath": str(self.workspace_root),
                    "capabilities": {
                        "textDocument": {
                            "synchronization": 2,
                            "completion": {"completionItem": {"snippetSupport": True}},
                            "hover": {},
                            "definition": {},
                            "references": {},
                            "documentHighlight": {},
                            "codeAction": {},
                        }
                    },
                },
            )

            self.is_initialized = True
            return True
        except Exception as e:
            print(f"Failed to start LSP: {e}")
            return False

    def _send_message(self, method: str, params: dict) -> Any:
        """Send LSP message and get response."""
        if not self.process:
            return None

        self.message_id += 1
        message = {
            "jsonrpc": "2.0",
            "id": self.message_id,
            "method": method,
            "params": params,
        }

        content = json.dumps(message)
        header = f"Content-Length: {len(content)}\r\n\r\n"

        try:
            self.process.stdin.write(header + content)
            self.process.stdin.flush()

            # Read response (simplified - real implementation needs proper framing)
            response_lines = []
            content_length = 0

            while True:
                line = self.process.stdout.readline()
                if not line:
                    break
                if line.startswith("Content-Length:"):
                    content_length = int(line.split(":")[1])
                if line.strip() == "":
                    if content_length:
                        content = self.process.stdout.read(content_length)
                        return json.loads(content)
                    break
        except Exception as e:
            print(f"LSP communication error: {e}")
            return None

    def get_completions(self, file_path: Path, line: int, char: int) -> list[dict]:
        """Get code completions (FR-024)."""
        if not self.is_initialized:
            return []

        try:
            result = self._send_message(
                "textDocument/completion",
                {
                    "textDocument": {"uri": f"file://{file_path}"},
                    "position": {"line": line, "character": char},
                },
            )
            return result.get("result", []) if result else []
        except Exception:
            return []

    def get_hover(self, file_path: Path, line: int, char: int) -> Optional[str]:
        """Get hover documentation (FR-029)."""
        if not self.is_initialized:
            return None

        try:
            result = self._send_message(
                "textDocument/hover",
                {
                    "textDocument": {"uri": f"file://{file_path}"},
                    "position": {"line": line, "character": char},
                },
            )
            if result and result.get("result"):
                return result["result"].get("contents", "")
        except Exception:
            pass
        return None

    def goto_definition(
        self, file_path: Path, line: int, char: int
    ) -> Optional[tuple[Path, int]]:
        """Go to definition (FR-027)."""
        if not self.is_initialized:
            return None

        try:
            result = self._send_message(
                "textDocument/definition",
                {
                    "textDocument": {"uri": f"file://{file_path}"},
                    "position": {"line": line, "character": char},
                },
            )
            if result and result.get("result"):
                location = (
                    result["result"][0]
                    if isinstance(result["result"], list)
                    else result["result"]
                )
                return (
                    Path(location["uri"].replace("file://", "")),
                    location["range"]["start"]["line"],
                )
        except Exception:
            pass
        return None

    def find_references(
        self, file_path: Path, line: int, char: int
    ) -> list[tuple[Path, int]]:
        """Find all references (FR-028)."""
        if not self.is_initialized:
            return []

        try:
            result = self._send_message(
                "textDocument/references",
                {
                    "textDocument": {"uri": f"file://{file_path}"},
                    "position": {"line": line, "character": char},
                    "context": {"includeDeclaration": True},
                },
            )
            if result and result.get("result"):
                refs = []
                for loc in result["result"]:
                    refs.append(
                        (
                            Path(loc["uri"].replace("file://", "")),
                            loc["range"]["start"]["line"],
                        )
                    )
                return refs
        except Exception:
            pass
        return []

    def rename_symbol(
        self, file_path: Path, line: int, char: int, new_name: str
    ) -> dict:
        """Rename symbol (FR-030)."""
        if not self.is_initialized:
            return {}

        try:
            result = self._send_message(
                "textDocument/rename",
                {
                    "textDocument": {"uri": f"file://{file_path}"},
                    "position": {"line": line, "character": char},
                    "newName": new_name,
                },
            )
            return result.get("result", {}) if result else {}
        except Exception:
            pass
        return {}

    def shutdown(self) -> None:
        """Shutdown LSP server."""
        if self.process:
            try:
                self._send_message("shutdown", {})
                self.process.stdin.write('{"jsonrpc": "2.0", "method": "exit"}\n')
                self.process.stdin.close()
                self.process.wait(timeout=5)
            except Exception:
                self.process.kill()
            finally:
                self.process = None
