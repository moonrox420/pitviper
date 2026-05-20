"""
Python syntax highlighter for QPlainTextEdit.
Provides real-time syntax highlighting for Python code.
"""

import re

from PySide6.QtGui import (
    QColor,
    QFont,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextDocument,
)




class PythonHighlighter(QSyntaxHighlighter):
    """Real-time Python syntax highlighter (FR-002)."""


    def __init__(self, document: QTextDocument) -> None:
        super().__init__(document)

        self.keyword_format = QTextCharFormat()
        self.keyword_format.setForeground(QColor(249, 38, 114))
        self.keyword_format.setFontWeight(QFont.Bold)

        self.string_format = QTextCharFormat()
        self.string_format.setForeground(QColor(230, 219, 116))

        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor(117, 113, 94))
        self.comment_format.setFontItalic(True)

        self.function_format = QTextCharFormat()
        self.function_format.setForeground(QColor(166, 226, 46))

        self.number_format = QTextCharFormat()
        self.number_format.setForeground(QColor(174, 129, 255))

        self.keywords = [
            r"\bdef\b",
            r"\bclass\b",
            r"\bif\b",
            r"\belif\b",
            r"\belse\b",
            r"\bfor\b",
            r"\bwhile\b",
            r"\breturn\b",
            r"\bimport\b",
            r"\bfrom\b",
            r"\bas\b",
            r"\btry\b",
            r"\bexcept\b",
            r"\bfinally\b",
            r"\braise\b",
            r"\bwith\b",
            r"\blambda\b",
            r"\byield\b",
            r"\bpass\b",
            r"\bbreak\b",
            r"\bcontinue\b",
            r"\band\b",
            r"\bor\b",
            r"\bnot\b",
            r"\bin\b",
            r"\bis\b",
            r"\bNone\b",
            r"\bTrue\b",
            r"\bFalse\b",
            r"\bself\b",
        ]


    def highlightBlock(self, text: str) -> None:  # noqa: N802
        """Apply syntax highlighting to a block of text."""
        for keyword in self.keywords:
            for match in re.finditer(keyword, text):
                start, end = match.span()
                self.setFormat(start, end - start, self.keyword_format)

        comment_start = text.find("#")
        if comment_start >= 0:
            self.setFormat(
                comment_start, len(text) - comment_start, self.comment_format
            )

        for quote in ['"', "'"]:
            pattern = f"{quote}[^{quote}]*{quote}"
            for match in re.finditer(pattern, text):
                start, end = match.span()
                self.setFormat(start, end - start, self.string_format)

        for match in re.finditer(r"\b\d+(?:\.\d+)?\b", text):
            start, end = match.span()
            self.setFormat(start, end - start, self.number_format)

        for match in re.finditer(r"def\s+(\w+)", text):
            start, end = match.span(1)
            self.setFormat(start, end - start, self.function_format)

        for match in re.finditer(r"class\s+(\w+)", text):
            start, end = match.span(1)
            self.setFormat(start, end - start, self.function_format)
