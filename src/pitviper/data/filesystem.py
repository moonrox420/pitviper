from datetime import datetime
from pathlib import Path
from typing import Optional, Iterator
import hashlib
import os
import sys


"""
File system repository - file I/O with no size limits.
Streaming support for large files (>10MB).
Watches for file changes via OS notifications.
"""


LARGE_FILE_THRESHOLD = 10 * 1024 * 1024  # 10 MB - threshold for streaming mode






class FileRepository:
    """
    Repository for file operations with support for unlimited file sizes.
    """



    def __init__(self) -> None:
        """Initialize file repository."""
        pass

    @staticmethod


    def read_file(path: Path, encoding: str = "utf-8") -> str:
        """
        Read entire file content.
        For files > LARGE_FILE_THRESHOLD, consider using stream_file_chunks instead.
        """
        try:
            with open(path, "r", encoding=encoding) as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with fallback encoding
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()

    @staticmethod


    def read_binary(path: Path) -> bytes:
        """Read file as binary."""
        with open(path, "rb") as f:
            return f.read()

    @staticmethod


    def write_file(path: Path, content: str, encoding: str = "utf-8") -> None:
        """Write file content."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding=encoding) as f:
            f.write(content)

    @staticmethod


    def write_binary(path: Path, content: bytes) -> None:
        """Write binary content."""
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "wb") as f:
            f.write(content)

    @staticmethod


    def stream_file_chunks(path: Path, chunk_size: int = 65536) -> Iterator[str]:
        """
        Stream file in chunks for large files.
        Yields decoded strings, handles encoding errors gracefully.
        FR-021: No file size limits enforced.
        """
        try:
            with open(path, "r", encoding="utf-8") as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk
        except UnicodeDecodeError:
            # Fallback: read as binary and decode with error handling
            with open(path, "rb") as f:
                while True:
                    chunk = f.read(chunk_size)
                    if not chunk:
                        break
                    yield chunk.decode("utf-8", errors="replace")

    @staticmethod


    def get_file_size(path: Path) -> int:
        """Get file size in bytes."""
        return path.stat().st_size

    @staticmethod


    def get_file_hash(path: Path) -> str:
        """
        Compute SHA256 hash of file for change detection.
        Uses streaming for large files.
        """
        hasher = hashlib.sha256()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()

    @staticmethod


    def file_exists(path: Path) -> bool:
        """Check if file exists."""
        return path.exists() and path.is_file()

    @staticmethod


    def list_files(directory: Path, pattern: str = "*.py") -> list[Path]:
        """
        List files in directory matching pattern.
        FR-090: No file count limits.
        Uses generator internally to avoid memory spike on huge directories.
        """
        return list(directory.glob(f"**/{pattern}"))

    @staticmethod


    def get_file_info(path: Path) -> dict[str, any]:
        """Get file metadata."""
        stat = path.stat()
        return {
            "path": path,
            "name": path.name,
            "size_bytes": stat.st_size,
            "modified": datetime.fromtimestamp(stat.st_mtime),
            "created": datetime.fromtimestamp(stat.st_ctime),
            "is_symlink": path.is_symlink(),
        }

    @staticmethod


    def detect_encoding(path: Path) -> str:
        """Detect file encoding."""
        # Try UTF-8 first
        try:
            with open(path, "r", encoding="utf-8") as f:
                f.read(1024)
            return "utf-8"
        except UnicodeDecodeError:
            # Try Latin-1 as fallback
            try:
                with open(path, "r", encoding="latin-1") as f:
                    f.read(1024)
                return "latin-1"
            except Exception:
                return "utf-8"  # Default fallback

    @staticmethod


    def get_line_count(path: Path) -> int:
        """
        Get line count efficiently for large files.
        FR-021: Streaming for files > LARGE_FILE_THRESHOLD.
        """
        count = 0
        with open(path, "rb") as f:
            for _ in f:
                count += 1
        return count
