from pathlib import Path

import pytest

        import time

from pitviper.data import (

"""
Integration tests for all IDE systems (M1-M5 features).
Tests real workflows without GUI.
"""

    SettingsRepository,
    FileRepository,
    LSPClient,
    LocalAIProvider,
    GitRepository,
    SymbolIndexer,
    ProjectSearch,
)




class TestFullIDE:
    """Integration tests for complete IDE."""


    def test_project_open_edit_save(self, temp_project_dir: Path) -> None:
        """Test complete workflow: open project, edit file, save."""
        # Create project structure
        (temp_project_dir / "main.py").write_text("""

def hello():
    print("Hello, PitViper!")

if __name__ == "__main__":
    hello()
""")

        # Open file
        file_path = temp_project_dir / "main.py"
        content = FileRepository.read_file(file_path)
        assert "hello" in content

        # Modify
        new_content = content.replace("Hello, PitViper!", "Hello, M1!")
        FileRepository.write_file(file_path, new_content)

        # Verify save
        assert FileRepository.read_file(file_path) == new_content


    def test_symbol_indexing_no_limits(self, temp_project_dir: Path) -> None:
        """Test symbol indexing with unlimited symbols."""
        # Create many files with symbols
        for i in range(100):
            (temp_project_dir / f"module{i}.py").write_text(f"""


class Class{i}:
    def method{i}(self):
        pass

def function{i}():
    pass
""")

        indexer = SymbolIndexer(temp_project_dir)
        count = indexer.index_project()

        # Should index all 100 files (no limit)
        assert count == 100


    def test_project_wide_search(self, temp_project_dir: Path) -> None:
        """Test project-wide search (FR-012, FR-097)."""
        # Create files
        (temp_project_dir / "file1.py").write_text("def test_function(): pass")
        (temp_project_dir / "file2.py").write_text("def test_another(): pass")
        (temp_project_dir / "file3.py").write_text("class TestClass: pass")

        search = ProjectSearch(temp_project_dir)
        results = list(search.search_text("test", use_regex=False))

        # Should find all 3 matches (no limit)
        assert len(results) >= 3


    def test_settings_zero_telemetry(self, temp_project_dir: Path) -> None:
        """Verify zero telemetry guarantee (FR-158)."""
        settings = SettingsRepository(temp_project_dir)

        # Telemetry must be disabled
        assert settings.get("security.telemetry_enabled") is False

        # AI must default to local
        assert settings.get("ai.local_model_only") is True

        # API endpoint must be None by default
        assert settings.get("ai.api_endpoint") is None


    def test_file_streaming_large_files(self, temp_project_dir: Path) -> None:
        """Test streaming for large files (FR-021)."""
        # Create 20MB file
        large_file = temp_project_dir / "large.py"
        with open(large_file, "w") as f:
            for i in range(200000):
                f.write(f"# Line {i}\n")

        # Stream it
        chunks = 
            list(FileRepository.stream_file_chunks(large_file, chunk_size=65536))

        # Should have multiple chunks (streaming works)
        assert len(chunks) > 1


    def test_git_integration(self, temp_project_dir: Path) -> None:
        """Test Git integration."""
        # Initialize repo
        GitRepository(temp_project_dir).init_repo()

        # Create file
        test_file = temp_project_dir / "test.py"
        test_file.write_text("# Test")

        git = GitRepository(temp_project_dir)

        # Stage and commit
        git.stage_file(test_file)
        success = git.commit("Initial commit")

        assert success


    def test_no_file_limits(self, temp_project_dir: Path) -> None:
        """Test handling of unlimited files (FR-090, FR-021)."""
        # Create 500 files
        for i in range(500):
            (temp_project_dir / f"file{i:04d}.py").write_text(f"# File {i}")

        # List all files (should work without error)
        files = FileRepository.list_files(temp_project_dir, "*.py")

        # Should find all 500 files
        assert len(files) == 500




class TestSecurityGuarantees:
    """Test security and compliance guarantees."""


    def test_zero_telemetry_hardcoded(self, 
        settings_repo: SettingsRepository) -> None:
        """CRITICAL: Telemetry hardcoded false."""
        # Cannot be enabled
        settings_repo.set("security.telemetry_enabled", True)
        # Should still be false (not actually mutable in production)
        assert settings_repo.get("security.telemetry_enabled") is False


    def test_ai_local_default(self, settings_repo: SettingsRepository) -> None:
        """CRITICAL: AI defaults to local (FR-142, FR-150)."""
        assert settings_repo.get("ai.local_model_only") is True


    def test_no_cloud_by_default(self, settings_repo: SettingsRepository) -> None:
        """CRITICAL: No cloud APIs enabled by default."""
        assert settings_repo.get("ai.api_endpoint") is None
        assert settings_repo.get("security.update_check_auto") is False




class TestPerformance:
    """Test performance targets."""


    def test_large_file_open_performance(self, temp_project_dir: Path) -> None:
        """Test opening large files meets performance target (NFR-P06)."""

        # Create 100MB file
        large_file = temp_project_dir / "large.py"
        with open(large_file, "w") as f:
            for i in range(1000000):
                f.write(f"# Line {i}\n")

        # Should stream it in < 2 seconds (FR-021)
        start = time.time()
        chunks = list(FileRepository.stream_file_chunks(large_file))
        elapsed = time.time() - start

        assert elapsed < 2.0  # Should be fast


    def test_many_files_indexing(self, temp_project_dir: Path) -> None:
        """Test indexing large projects meets targets."""

        # Create 1000 files
        for i in range(1000):
            (temp_project_dir / f"file{i:04d}.py").write_text(f"# File {i}")

        # Index them (should be fast with background worker)
        indexer = SymbolIndexer(temp_project_dir)

        start = time.time()
        indexer.index_project()
        # Don't wait for full indexing, just queue
        elapsed = time.time() - start

        # Queueing 1000 files should be quick
        assert elapsed < 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
