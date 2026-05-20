"""
pitviper.ui.editor.highlighter
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Token-accurate Python 3.x syntax highlighter.
Handles strings (including triple-quoted and f-strings), comments,
keywords, decorators, builtins, numbers, type annotations, and operators.
"""

from __future__ import annotations

import re
from typing import NamedTuple

from PySide6.QtCore import QRegularExpression
from PySide6.QtGui import (
    QColor,
    QFont,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextDocument,
)


# ---------------------------------------------------------------------------
# Token format registry
# ---------------------------------------------------------------------------

class _Fmt(NamedTuple):
    fg: str
    bold: bool = False
    italic: bool = False


# Viper Dark palette — matches the QSS dark theme exactly
_PALETTE: dict[str, _Fmt] = {
    "keyword":      _Fmt("#C792EA", bold=True),
    "builtin":      _Fmt("#82AAFF"),
    "decorator":    _Fmt("#FFD580"),
    "string":       _Fmt("#C3E88D"),
    "fstring":      _Fmt("#B2E57A"),
    "comment":      _Fmt("#546E7A", italic=True),
    "number":       _Fmt("#F78C6C"),
    "operator":     _Fmt("#89DDFF"),
    "type_hint":    _Fmt("#FFCB6B"),
    "self":         _Fmt("#F07178", italic=True),
    "class_name":   _Fmt("#FFCB6B", bold=True),
    "magic":        _Fmt("#89DDFF", italic=True),
    "error":        _Fmt("#FF5370"),
}


def _make_format(spec: _Fmt) -> QTextCharFormat:
    fmt = QTextCharFormat()
    fmt.setForeground(QColor(spec.fg))
    if spec.bold:
        fmt.setFontWeight(QFont.Weight.Bold)
    if spec.italic:
        fmt.setFontItalic(True)
    return fmt


_FORMATS: dict[str, QTextCharFormat] = {k: _make_format(v) for k, v in _PALETTE.items()}


# ---------------------------------------------------------------------------
# Rule definitions
# ---------------------------------------------------------------------------

_KEYWORDS = (
    "False", "None", "True", "and", "as", "assert", "async", "await",
    "break", "class", "continue", "def", "del", "elif", "else", "except",
    "finally", "for", "from", "global", "if", "import", "in", "is",
    "lambda", "nonlocal", "not", "or", "pass", "raise", "return",
    "try", "while", "with", "yield",
)

_BUILTINS = (
    "abs", "aiter", "all", "anext", "any", "ascii", "bin", "bool",
    "breakpoint", "bytearray", "bytes", "callable", "chr", "classmethod",
    "compile", "complex", "copyright", "credits", "delattr", "dict", "dir",
    "divmod", "enumerate", "eval", "exec", "exit", "filter", "float",
    "format", "frozenset", "getattr", "globals", "hasattr", "hash",
    "help", "hex", "id", "input", "int", "isinstance", "issubclass",
    "iter", "len", "license", "list", "locals", "map", "max", "memoryview",
    "min", "next", "object", "oct", "open", "ord", "pow", "print",
    "property", "quit", "range", "repr", "reversed", "round", "set",
    "setattr", "slice", "sorted", "staticmethod", "str", "sum", "super",
    "tuple", "type", "vars", "zip",
    # Common exceptions
    "Exception", "ValueError", "TypeError", "KeyError", "IndexError",
    "AttributeError", "RuntimeError", "StopIteration", "OSError",
    "IOError", "FileNotFoundError", "NotImplementedError", "NameError",
    "ImportError", "ModuleNotFoundError", "PermissionError",
    "TimeoutError", "ConnectionError", "UnicodeDecodeError",
    "UnicodeEncodeError", "OverflowError", "ZeroDivisionError",
    "MemoryError", "RecursionError", "SystemExit", "KeyboardInterrupt",
    "GeneratorExit", "ArithmeticError", "LookupError", "SyntaxError",
    "IndentationError", "TabError", "SystemError", "ReferenceError",
    "EnvironmentError", "BufferError", "EOFError", "BaseException",
    "Warning", "DeprecationWarning", "PendingDeprecationWarning",
    "RuntimeWarning", "SyntaxWarning", "UserWarning", "FutureWarning",
    "ImportWarning", "UnicodeWarning", "ResourceWarning",
)

_OPERATORS = r'[+\-\*/%=<>!&|^~@]|//|//|<<|>>|==|!=|<=|>=|\*\*|->'

_SimpleRule = tuple[QRegularExpression, str]


def _kw_pattern(words: tuple[str, ...]) -> str:
    joined = "|".join(re.escape(w) for w in words)
    return rf"\b(?:{joined})\b"


_SIMPLE_RULES: list[_SimpleRule] = [
    # Numbers: hex, binary, octal, float, complex, int (must come before operators)
    (QRegularExpression(
        r"\b0[xX][0-9A-Fa-f_]+\b"
        r"|\b0[bB][01_]+\b"
        r"|\b0[oO][0-7_]+\b"
        r"|\b\d[\d_]*\.[\d_]*(?:[eE][+-]?\d+)?[jJ]?"
        r"|\b\d[\d_]*[eE][+-]?\d+[jJ]?"
        r"|\b\d[\d_]*[jJ]?"
     ), "number"),

    # Decorators
    (QRegularExpression(r"@[A-Za-z_][A-Za-z0-9_.]*"), "decorator"),

    # self / cls
    (QRegularExpression(r"\b(?:self|cls)\b"), "self"),

    # Dunder magic names
    (QRegularExpression(r"\b__[A-Za-z_][A-Za-z0-9_]*__\b"), "magic"),

    # Keywords (exact word boundaries)
    (QRegularExpression(_kw_pattern(_KEYWORDS)), "keyword"),

    # Builtins
    (QRegularExpression(_kw_pattern(_BUILTINS)), "builtin"),

    # Operators
    (QRegularExpression(_OPERATORS), "operator"),

    # class ClassName — highlight the name
    (QRegularExpression(r"\bclass\s+([A-Za-z_][A-Za-z0-9_]*)"), "class_name"),
]


# ---------------------------------------------------------------------------
# Multi-line state constants
# ---------------------------------------------------------------------------

_STATE_NORMAL: int = 0
_STATE_TRIPLE_DQ: int = 1   # inside """..."""
_STATE_TRIPLE_SQ: int = 2   # inside '''...'''
_STATE_TRIPLE_FSTR_DQ: int = 3
_STATE_TRIPLE_FSTR_SQ: int = 4


# ---------------------------------------------------------------------------
# Highlighter
# ---------------------------------------------------------------------------

class PythonHighlighter(QSyntaxHighlighter):
    """
    Accurate, multi-state Python 3.x syntax highlighter.

    Handles:
    - Triple-quoted strings that span multiple lines
    - f-strings (coloured differently from regular strings)
    - Raw strings (r"...", rb"...", etc.)
    - Comments (to end of line, not inside strings)
    - All numeric literal forms
    - Decorators, magic names, self/cls
    - Operator highlighting
    """

    def __init__(self, document: QTextDocument) -> None:
        super().__init__(document)
        self._rules = _SIMPLE_RULES

    # ------------------------------------------------------------------
    # QSyntaxHighlighter override
    # ------------------------------------------------------------------

    def highlightBlock(self, text: str) -> None:  # noqa: N802
        """Called by Qt for each text block (line) that needs re-highlighting."""
        prev_state = self.previousBlockState()
        state = prev_state if prev_state in (
            _STATE_TRIPLE_DQ, _STATE_TRIPLE_SQ,
            _STATE_TRIPLE_FSTR_DQ, _STATE_TRIPLE_FSTR_SQ,
        ) else _STATE_NORMAL

        # If we are continuing a multi-line string, find its end first
        if state != _STATE_NORMAL:
            state = self._continue_multiline(text, state)
            if state != _STATE_NORMAL:
                # Entire line is inside the multiline string
                self.setCurrentBlockState(state)
                return

        # Normal line processing
        i = 0
        length = len(text)
        while i < length:
            # -- Comment --------------------------------------------------
            if text[i] == "#":
                self.setFormat(i, length - i, _FORMATS["comment"])
                break

            # -- String start ---------------------------------------------
            str_match = _STRING_START.match(text, i)
            if str_match:
                i = self._handle_string_start(text, i, str_match)
                state = self.currentBlockState()
                if state in (_STATE_TRIPLE_DQ, _STATE_TRIPLE_SQ,
                             _STATE_TRIPLE_FSTR_DQ, _STATE_TRIPLE_FSTR_SQ):
                    self.setCurrentBlockState(state)
                    return  # rest of line is inside multi-line string
                continue

            i += 1

        # Apply simple (single-line) rules over the non-string regions
        if state == _STATE_NORMAL:
            self._apply_simple_rules(text)
        self.setCurrentBlockState(_STATE_NORMAL)

    # ------------------------------------------------------------------
    # String handling
    # ------------------------------------------------------------------

    def _handle_string_start(
        self,
        text: str,
        pos: int,
        match: re.Match,  # type: ignore[type-arg]
    ) -> int:
        prefix = (match.group(1) or "").lower()
        quote = match.group(2)
        is_fstring = "f" in prefix
        start = match.start()

        if len(quote) == 3:
            # Triple-quoted: might span lines
            end_pos = text.find(quote, start + len(prefix) + 3)
            if end_pos == -1:
                # Does not close on this line
                self.setFormat(start, len(text) - start,
                               _FORMATS["fstring"] if is_fstring else _FORMATS["string"])
                state = (
                    _STATE_TRIPLE_FSTR_DQ if is_fstring and quote == '"""'
                    else _STATE_TRIPLE_FSTR_SQ if is_fstring
                    else _STATE_TRIPLE_DQ if quote == '"""'
                    else _STATE_TRIPLE_SQ
                )
                self.setCurrentBlockState(state)
                return len(text)
            else:
                end = end_pos + 3
                self.setFormat(start, end - start,
                               _FORMATS["fstring"] if is_fstring else _FORMATS["string"])
                return end
        else:
            # Single-line string — scan for close quote (respecting escapes)
            q = quote[0]
            j = start + len(prefix) + 1
            while j < len(text):
                c = text[j]
                if c == "\\":
                    j += 2
                    continue
                if c == q:
                    j += 1
                    break
                j += 1
            self.setFormat(start, j - start,
                           _FORMATS["fstring"] if is_fstring else _FORMATS["string"])
            return j

    def _continue_multiline(self, text: str, state: int) -> int:
        """Colour the continuation of a multi-line string; return new state."""
        is_fstring = state in (_STATE_TRIPLE_FSTR_DQ, _STATE_TRIPLE_FSTR_SQ)
        quote = ('"""' if state in (_STATE_TRIPLE_DQ, _STATE_TRIPLE_FSTR_DQ)
                 else "'''")
        fmt = _FORMATS["fstring"] if is_fstring else _FORMATS["string"]

        end_pos = text.find(quote)
        if end_pos == -1:
            self.setFormat(0, len(text), fmt)
            return state
        else:
            self.setFormat(0, end_pos + len(quote), fmt)
            return _STATE_NORMAL

    # ------------------------------------------------------------------
    # Simple rule application
    # ------------------------------------------------------------------

    def _apply_simple_rules(self, text: str) -> None:
        for pattern, token_type in self._rules:
            fmt = _FORMATS[token_type]
            match = pattern.match(text)
            while match.hasMatch():
                # For class_name, only colour captured group 1 if present
                if token_type == "class_name":
                    cg = match.capturedStart(1)
                    if cg >= 0:
                        self.setFormat(cg, match.capturedLength(1), fmt)
                else:
                    self.setFormat(match.capturedStart(), match.capturedLength(), fmt)
                match = pattern.match(text, match.capturedEnd())


# ---------------------------------------------------------------------------
# Compiled string-start pattern (prefix + quote)
# ---------------------------------------------------------------------------

_STRING_START = re.compile(
    r'([bBfFrRuU]{0,3})'            # optional prefix
    r'("""|\'\'\' |"|\')'            # opening quote (triple or single)
)
