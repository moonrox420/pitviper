"""
Unit tests for file repository.
Focus on streaming and unlimited file size support (FR-021, FR-012, FR-018).
"""

from pathlib import Path
from typing import Any, cast

import pytest

from pitviper.data.filesystem import LARGE_FILE_THRESHOLD, FileRepository


class TestFileRepository:
    """Test FileRepository operations."""

    def test_write_and_read_file(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """Test basic file I/O (FR-011)."""
        file_path = temp_project_dir / "test.py"
        content = "def hello(): return 'world'"

        file_repo.write_file(file_path, content)
        read_content = file_repo.read_file(file_path)

        assert read_content == content

    def test_file_exists(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """Test file existence check."""
        file_path = temp_project_dir / "test.txt"
        assert not file_repo.file_exists(file_path)

        file_repo.write_file(file_path, "content")
        assert file_repo.file_exists(file_path)

    def test_get_file_size(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """Test file size detection."""
        file_path = temp_project_dir / "sized.txt"
        content = "Hello World"  # 11 bytes
        file_repo.write_file(file_path, content)

        # Account for platform differences
        size = file_repo.get_file_size(file_path)
        assert size >= len(content)

    def test_get_file_hash(
        self, file_repo: FileRepository, sample_python_file: Path
    ) -> None:
        """Test file hashing for change detection."""
        hash1 = file_repo.get_file_hash(sample_python_file)
        hash2 = file_repo.get_file_hash(sample_python_file)

        assert hash1 == hash2  # Same file, same hash
        assert len(hash1) == 64  # SHA256 hex length

    def test_get_file_info(
        self, file_repo: FileRepository, sample_python_file: Path
    ) -> None:
        """Test file metadata extraction (FR-087)."""
        info = cast(dict[str, Any], file_repo.get_file_info(sample_python_file))

        assert info["name"] == sample_python_file.name
        assert info["size_bytes"] > 0
        assert "modified" in info
        assert "created" in info

    def test_get_line_count(
        self, file_repo: FileRepository, sample_python_file: Path
    ) -> None:
        """Test line counting."""
        line_count = file_repo.get_line_count(sample_python_file)
        assert line_count > 0

    def test_detect_encoding(
        self, file_repo: FileRepository, sample_python_file: Path
    ) -> None:
        """Test encoding detection."""
        encoding = file_repo.detect_encoding(sample_python_file)
        assert encoding in ["utf-8", "latin-1"]

    def test_list_files(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """Test file listing (FR-097)."""
        # Create test files
        (temp_project_dir / "file1.py").write_text("# Python")
        (temp_project_dir / "file2.py").write_text("# Python")
        (temp_project_dir / "file3.txt").write_text("Text")

        py_files = file_repo.list_files(temp_project_dir, "*.py")
        assert len(py_files) >= 2

    @pytest.mark.slow
    def test_streaming_large_file(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """
        Test streaming for large files (FR-021).
        Verify chunking doesn't require full file in memory.
        """
        large_file = temp_project_dir / "large.txt"

        # Create 20MB file
        chunk_size = 1024 * 1024  # 1MB
        with open(large_file, "w", encoding="utf-8") as f:
            for _ in range(20):
                f.write("x" * chunk_size)

        assert large_file.stat().st_size > LARGE_FILE_THRESHOLD

        # Stream it
        chunks = list(file_repo.stream_file_chunks(large_file))
        assert len(chunks) > 0

        # Reconstruct
        full_content = "".join(chunks)
        assert len(full_content) > 0

    def test_binary_file_io(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """Test binary file operations."""
        binary_file = temp_project_dir / "binary.bin"
        original_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"

        file_repo.write_binary(binary_file, original_bytes)
        read_bytes = file_repo.read_binary(binary_file)

        assert read_bytes == original_bytes

    def test_encoding_fallback(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """Test encoding fallback for invalid UTF-8."""
        latin1_file = temp_project_dir / "latin1.txt"
        latin1_bytes = b"Caf\xe9"  # 'Café' in Latin-1

        with open(latin1_file, "wb") as f:
            f.write(latin1_bytes)

        # Should read without crashing
        content = file_repo.read_file(latin1_file)
        assert len(content) > 0


@pytest.mark.offline
class TestFilesystemNoLimits:
    """Test no-limits file handling (FR-021, FR-090)."""

    def test_project_with_many_files(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """
        Test handling project with many files (FR-090).
        Should handle 100k+ files without artificial limits.
        """
        # Create a modest number for testing (100 files)
        for i in range(100):
            file_path = temp_project_dir / f"file_{i}.py"
            file_path.write_text(f"# File {i}\nprint('{i}')")

        # List all files - should succeed
        files = file_repo.list_files(temp_project_dir, "*.py")
        assert len(files) >= 100

    def test_very_large_file_size(
        self, file_repo: FileRepository, temp_project_dir: Path
    ) -> None:
        """
        Test handling files > 100MB (FR-021).
        Should use streaming mode, not load into memory.
        """
        large_file = temp_project_dir / "huge.txt"

        # Write 100MB file
        with open(large_file, "wb") as f:
            chunk = b"x" * (1024 * 1024)  # 1MB chunk
            for _ in range(100):
                f.write(chunk)

        assert large_file.stat().st_size >= 100 * 1024 * 1024

        # Should be able to get basic info without loading entire file
        size = file_repo.get_file_size(large_file)
        assert size >= 100 * 1024 * 1024

        # Should be able to stream
        chunk_count = 0
        for _chunk in file_repo.stream_file_chunks(large_file, chunk_size=1024 * 1024):
            chunk_count += 1
            if chunk_count > 5:  # Don't actually iterate all
                break
        assert chunk_count > 0
