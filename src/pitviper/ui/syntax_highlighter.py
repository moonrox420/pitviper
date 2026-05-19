import re

from PySide6.QtCore import QRegularExpression
from PySide6.QtGui import (





"""
Python syntax highlighter for QPlainTextEdit.
Provides real-time syntax highlighting for Python code.
"""

    QSyntaxHighlighter,
    QTextDocument,
    QTextCharFormat,
    QColor,
    QFont,
)








class PythonHighlighter(QSyntaxHighlighter):
    """Real-time Python syntax highlighter (FR-002)."""




    def __init__(self, document: QTextDocument) -> None:
        super().__init__(document)

        # Define formats
        self.keyword_format = QTextCharFormat()
        self.keyword_format.setForeground(QColor(249, 38, 114))  # Magenta
        self.keyword_format.setFontWeight(QFont.Bold)

        self.string_format = QTextCharFormat()
        self.string_format.setForeground(QColor(230, 219, 116))  # Yellow

        self.comment_format = QTextCharFormat()
        self.comment_format.setForeground(QColor(117, 113, 94))  # Gray
        self.comment_format.setFontItalic(True)

        self.function_format = QTextCharFormat()
        self.function_format.setForeground(QColor(166, 226, 46))  # Green

        self.number_format = QTextCharFormat()
        self.number_format.setForeground(QColor(174, 129, 255))  # Purple

        # Python keywords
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




    def highlightBlock(self, text: str) -> None:
        """Apply syntax highlighting to a block of text."""
        # Keywords
        for keyword in self.keywords:
            for match in re.finditer(keyword, text):
                start, end = match.span()
                self.setFormat(start, end - start, self.keyword_format)

        # Comments
        comment_start = text.find("#")
        if comment_start >= 0:
            self.setFormat(
                comment_start, len(text) - comment_start, self.comment_format
            )

        # Strings (simple: doesn't handle escapes perfectly but good enough for now)
        for quote in ['"', "'"]:
            pattern = f"{quote}[^{quote}]*{quote}"
            for match in re.finditer(pattern, text):
                start, end = match.span()
                self.setFormat(start, end - start, self.string_format)

        # Numbers
        for match in re.finditer(r"\b\d+(?:\.\d+)?\b", text):
            start, end = match.span()
            self.setFormat(start, end - start, self.number_format)

        # Function definitions
        for match in re.finditer(r"def\s+(\w+)", text):
            start, end = match.span(1)
            self.setFormat(start, end - start, self.function_format)

        # Class definitions
        for match in re.finditer(r"class\s+(\w+)", text):
            start, end = match.span(1)
            self.setFormat(start, end - start, self.function_format)
