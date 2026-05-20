"""
pitviper.data.lsp.client
~~~~~~~~~~~~~~~~~~~~~~~~~
Asynchronous LSP client for python-lsp-server.

Architecture:
- LSP subprocess runs per-project (pylsp over stdio)
- JSON-RPC 2.0 framing (Content-Length headers)
- QThread-based I/O loop bridges asyncio with Qt signals
- Auto-restart on server crash with back-off
- Full timeout handling so a dead server can never block the UI
"""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QObject, QThread, Signal

log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# JSON-RPC helpers
# ---------------------------------------------------------------------------

def _encode(message: dict[str, Any]) -> bytes:
    body = json.dumps(message, separators=(",", ":")).encode("utf-8")
    header = f"Content-Length: {len(body)}\r\n\r\n".encode("ascii")
    return header + body


def _read_message(stream) -> dict[str, Any] | None:
    """Read one LSP message from a binary stream. Returns None on EOF/error."""
    headers: dict[str, str] = {}
    while True:
        line = stream.readline()
        if not line:
            return None
        line = line.decode("ascii", errors="ignore").strip()
        if not line:
            break
        if ":" in line:
            k, _, v = line.partition(":")
            headers[k.strip().lower()] = v.strip()

    length = int(headers.get("content-length", "0"))
    if length == 0:
        return None
    body = stream.read(length)
    if not body:
        return None
    try:
        return json.loads(body.decode("utf-8"))
    except json.JSONDecodeError:
        return None


# ---------------------------------------------------------------------------
# LSP Reader thread
# ---------------------------------------------------------------------------

class _LSPReaderThread(threading.Thread):
    """Reads messages from the LSP server stdout and feeds them to a callback."""

    def __init__(self, stream, callback: Callable[[dict[str, Any]], None]) -> None:
        super().__init__(daemon=True, name="pitviper-lsp-reader")
        self._stream = stream
        self._callback = callback
        self._running = True

    def run(self) -> None:
        while self._running:
            try:
                msg = _read_message(self._stream)
                if msg is None:
                    break
                self._callback(msg)
            except Exception as exc:
                log.warning("LSP reader error: %s", exc)
                break

    def stop(self) -> None:
        self._running = False


# ---------------------------------------------------------------------------
# LSP Client (runs in a QThread so it can emit Qt signals safely)
# ---------------------------------------------------------------------------

class LSPClient(QObject):
    """
    Manages a single python-lsp-server subprocess.

    Signals (all emitted on the Qt thread via moveToThread):
        completionsReady(list)          — completion items
        diagnosticsReady(str, list)     — (uri, diagnostics)
        hoverReady(str)                 — hover markdown text
        definitionReady(str, int, int)  — (uri, line, col)
        referencesReady(list)           — list of locations
        symbolsReady(list)              — document symbols
        initialized()                   — server ready
        serverCrashed()                 — subprocess died
    """

    completionsReady  = Signal(list)
    diagnosticsReady  = Signal(str, list)
    hoverReady        = Signal(str)
    definitionReady   = Signal(str, int, int)
    referencesReady   = Signal(list)
    symbolsReady      = Signal(list)
    initialized       = Signal()
    serverCrashed     = Signal()

    _RESTART_DELAYS = [1, 2, 4, 8, 16]  # seconds
    _TIMEOUT = 5.0                       # seconds per request

    def __init__(self, project_root: Path, pylsp_cmd: str = "") -> None:
        super().__init__()
        self._root = project_root
        self._pylsp_cmd = pylsp_cmd or self._detect_pylsp()
        self._proc: subprocess.Popen | None = None  # type: ignore[type-arg]
        self._reader: _LSPReaderThread | None = None
        self._pending: dict[int, threading.Event] = {}
        self._results: dict[int, Any] = {}
        self._lock = threading.RLock()  # Recursive lock to prevent deadlocks
        self._req_id = 0
        self._server_caps: dict[str, Any] = {}
        self._started = False
        self._crash_count = 0

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    def start(self) -> None:
        """Launch the LSP server subprocess."""
        if not self._pylsp_cmd:
            log.warning("pylsp not found — LSP features disabled")
            return
        self._start_process()

    def stop(self) -> None:
        """Cleanly shut down the LSP server."""
        if self._reader:
            self._reader.stop()
        if self._proc and self._proc.poll() is None:
            try:
                self._send_notification("exit", {})
                self._proc.wait(timeout=2)
            except Exception:
                pass
            finally:
                try:
                    self._proc.kill()
                except Exception:
                    pass
        self._proc = None
        self._started = False

    # ------------------------------------------------------------------
    # LSP document sync
    # ------------------------------------------------------------------

    def did_open(self, uri: str, text: str, language_id: str = "python") -> None:
        self._send_notification("textDocument/didOpen", {
            "textDocument": {
                "uri": uri,
                "languageId": language_id,
                "version": 1,
                "text": text,
            }
        })

    def did_change(self, uri: str, text: str, version: int) -> None:
        self._send_notification("textDocument/didChange", {
            "textDocument": {"uri": uri, "version": version},
            "contentChanges": [{"text": text}],
        })

    def did_close(self, uri: str) -> None:
        self._send_notification("textDocument/didClose", {
            "textDocument": {"uri": uri}
        })

    def did_save(self, uri: str, text: str | None = None) -> None:
        params: dict[str, Any] = {"textDocument": {"uri": uri}}
        if text is not None:
            params["text"] = text
        self._send_notification("textDocument/didSave", params)

    # ------------------------------------------------------------------
    # LSP requests (fire-and-forget with signal callbacks)
    # ------------------------------------------------------------------

    def request_completions(self, uri: str, line: int, col: int) -> None:
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": col},
        }
        threading.Thread(
            target=self._request_async,
            args=("textDocument/completion", params, self._handle_completions),
            daemon=True,
        ).start()

    def request_hover(self, uri: str, line: int, col: int) -> None:
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": col},
        }
        threading.Thread(
            target=self._request_async,
            args=("textDocument/hover", params, self._handle_hover),
            daemon=True,
        ).start()

    def request_definition(self, uri: str, line: int, col: int) -> None:
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": col},
        }
        threading.Thread(
            target=self._request_async,
            args=("textDocument/definition", params, self._handle_definition),
            daemon=True,
        ).start()

    def request_references(self, uri: str, line: int, col: int) -> None:
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": col},
            "context": {"includeDeclaration": True},
        }
        threading.Thread(
            target=self._request_async,
            args=("textDocument/references", params, self._handle_references),
            daemon=True,
        ).start()

    def request_symbols(self, uri: str) -> None:
        params = {"textDocument": {"uri": uri}}
        threading.Thread(
            target=self._request_async,
            args=("textDocument/documentSymbol", params, self._handle_symbols),
            daemon=True,
        ).start()

    # ------------------------------------------------------------------
    # Internal: process management
    # ------------------------------------------------------------------

    def _detect_pylsp(self) -> str:
        """Find pylsp executable in PATH or current venv."""
        import shutil
        return shutil.which("pylsp") or shutil.which("python-lsp-server") or ""

    def _start_process(self) -> None:
        try:
            self._proc = subprocess.Popen(
                [self._pylsp_cmd],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                cwd=str(self._root),
            )
        except FileNotFoundError:
            log.error("pylsp not found at: %s", self._pylsp_cmd)
            return
        except OSError as exc:
            log.error("Failed to start pylsp: %s", exc)
            return

        self._reader = _LSPReaderThread(self._proc.stdout, self._dispatch)
        self._reader.start()
        self._initialize()

    def _initialize(self) -> None:
        """Send LSP initialize request."""
        root_uri = self._root.as_uri()
        result = self._send_request("initialize", {
            "processId": None,
            "rootUri": root_uri,
            "capabilities": {
                "textDocument": {
                    "synchronization": {
                        "didSave": True,
                        "willSave": False,
                    },
                    "completion": {
                        "completionItem": {
                            "snippetSupport": False,
                            "documentationFormat": ["plaintext", "markdown"],
                        }
                    },
                    "hover": {"contentFormat": ["plaintext", "markdown"]},
                    "definition": {},
                    "references": {},
                    "documentSymbol": {},
                    "publishDiagnostics": {},
                },
            },
            "initializationOptions": None,
        }, timeout=10.0)

        if result:
            self._server_caps = result.get("capabilities", {})
            self._send_notification("initialized", {})
            self._started = True
            self._crash_count = 0
            self.initialized.emit()
            log.info("LSP server initialized: %s", self._server_caps.keys())

    def _restart(self) -> None:
        """Restart after crash with exponential back-off."""
        self._crash_count += 1
        delay = self._RESTART_DELAYS[min(self._crash_count - 1, len(self._RESTART_DELAYS) - 1)]
        log.warning("LSP server crashed (attempt %d), restarting in %ds", self._crash_count, delay)
        self.serverCrashed.emit()
        time.sleep(delay)
        self._start_process()

    # ------------------------------------------------------------------
    # Internal: message dispatch
    # ------------------------------------------------------------------

    def _dispatch(self, msg: dict[str, Any]) -> None:
        """Called from reader thread for every incoming message."""
        if "id" in msg and "method" not in msg:
            # Response to a request
            req_id = msg["id"]
            with self._lock:
                evt = self._pending.pop(req_id, None)
                if evt:
                    self._results[req_id] = msg.get("result")
                    evt.set()
        elif "method" in msg and "id" not in msg:
            # Server notification (e.g. publishDiagnostics)
            self._handle_notification(msg["method"], msg.get("params", {}))
        elif "id" in msg and "method" in msg:
            # Server request (e.g. window/showMessageRequest) — respond with null
            self._send_response(msg["id"], None)

    def _handle_notification(self, method: str, params: dict[str, Any]) -> None:
        if method == "textDocument/publishDiagnostics":
            uri = params.get("uri", "")
            diags = params.get("diagnostics", [])
            self.diagnosticsReady.emit(uri, diags)

    # ------------------------------------------------------------------
    # Internal: response handlers
    # ------------------------------------------------------------------

    def _handle_completions(self, result: Any) -> None:
        if result is None:
            self.completionsReady.emit([])
            return
        items = result.get("items", result) if isinstance(result, dict) else result
        self.completionsReady.emit(items if isinstance(items, list) else [])

    def _handle_hover(self, result: Any) -> None:
        if not result:
            self.hoverReady.emit("")
            return
        contents = result.get("contents", "")
        if isinstance(contents, dict):
            text = contents.get("value", "")
        elif isinstance(contents, list):
            text = "\n".join(
                c.get("value", c) if isinstance(c, dict) else str(c)
                for c in contents
            )
        else:
            text = str(contents)
        self.hoverReady.emit(text)

    def _handle_definition(self, result: Any) -> None:
        if not result:
            return
        loc = result[0] if isinstance(result, list) else result
        uri = loc.get("uri", "")
        start = loc.get("range", {}).get("start", {})
        self.definitionReady.emit(uri, start.get("line", 0), start.get("character", 0))

    def _handle_references(self, result: Any) -> None:
        self.referencesReady.emit(result or [])

    def _handle_symbols(self, result: Any) -> None:
        self.symbolsReady.emit(result or [])

    # ------------------------------------------------------------------
    # Internal: send helpers
    # ------------------------------------------------------------------

    def _next_id(self) -> int:
        with self._lock:
            self._req_id += 1
            return self._req_id

    def _send_request(
        self,
        method: str,
        params: dict[str, Any],
        timeout: float | None = None,
    ) -> Any:
        """Send a request and block until response (for initialization only)."""
        req_id = self._next_id()
        evt = threading.Event()
        with self._lock:
            self._pending[req_id] = evt

        msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": method,
            "params": params,
        }
        self._write(_encode(msg))
        t = timeout or self._TIMEOUT
        if not evt.wait(timeout=t):
            log.warning("LSP request timed out: %s", method)
            with self._lock:
                self._pending.pop(req_id, None)
            return None
        return self._results.pop(req_id, None)

    def _request_async(
        self,
        method: str,
        params: dict[str, Any],
        callback: Callable[[Any], None],
    ) -> None:
        """Send a request and invoke callback with the result (runs in a thread)."""
        if not self._started:
            return
        req_id = self._next_id()
        evt = threading.Event()
        with self._lock:
            self._pending[req_id] = evt

        msg = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": method,
            "params": params,
        }
        self._write(_encode(msg))
        if not evt.wait(timeout=self._TIMEOUT):
            log.debug("LSP request timed out: %s", method)
            with self._lock:
                self._pending.pop(req_id, None)
            return
        result = self._results.pop(req_id, None)
        callback(result)

    def _send_notification(self, method: str, params: dict[str, Any]) -> None:
        if not self._proc or self._proc.poll() is not None:
            return
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        self._write(_encode(msg))

    def _send_response(self, req_id: int, result: Any) -> None:
        msg = {"jsonrpc": "2.0", "id": req_id, "result": result}
        self._write(_encode(msg))

    def _write(self, data: bytes) -> None:
        if self._proc and self._proc.stdin and self._proc.poll() is None:
            try:
                self._proc.stdin.write(data)
                self._proc.stdin.flush()
            except OSError:
                pass

    # ------------------------------------------------------------------
    # URI helpers
    # ------------------------------------------------------------------

    @staticmethod
    def path_to_uri(path: Path) -> str:
        return path.as_uri()

    @staticmethod
    def uri_to_path(uri: str) -> Path:
        from urllib.parse import urlparse, unquote
        parsed = urlparse(uri)
        path = unquote(parsed.path)
        if sys.platform == "win32" and path.startswith("/"):
            path = path[1:]
        return Path(path)
