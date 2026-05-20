from pathlib import Path
import time

import pytest

from pitviper.data import (

"""
Integration tests for all IDE systems (M1-M5 features).
Tests real workflows without GUI.
"""



    FileRepository,
    GitRepository,
    ProjectSearch,
    SettingsRepository,
    SymbolIndexer,
)




class TestFullIDE:
    """Integration tests for complete IDE."""


    def test_project_open_edit_save(self, temp_project_dir: Path) -> None:
        """Test complete workflow: open project, edit file, save."""
        (temp_project_dir / "main.py").write_text("""

def hello():
    print("Hello, PitViper!")

if __name__ == "__main__":
    hello()
""")

        file_path = temp_project_dir / "main.py"
        content = FileRepository.read_file(file_path)
        assert "hello" in content

        new_content = content.replace("Hello, PitViper!", "Hello, M1!")
        FileRepository.write_file(file_path, new_content)

        assert FileRepository.read_file(file_path) == new_content


    def test_symbol_indexing_no_limits(self, temp_project_dir: Path) -> None:
        """Test symbol indexing with unlimited symbols."""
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

        assert count == 100


    def test_project_wide_search(self, temp_project_dir: Path) -> None:
        """Test project-wide search (FR-012, FR-097)."""
        (temp_project_dir / "file1.py").write_text("def test_function(): pass")
        (temp_project_dir / "file2.py").write_text("def test_another(): pass")
        (temp_project_dir / "file3.py").write_text("class TestClass: pass")

        search = ProjectSearch(temp_project_dir)
        results = list(search.search_text("test", use_regex=False))

        assert len(results) >= 3


    def test_settings_zero_telemetry(self, temp_project_dir: Path) -> None:
        """Verify zero telemetry guarantee (FR-158)."""
        settings = SettingsRepository(temp_project_dir)

        assert settings.get("security.telemetry_enabled") is False
        assert settings.get("ai.local_model_only") is True
        assert settings.get("ai.api_endpoint") is None


    def test_file_streaming_large_files(self, temp_project_dir: Path) -> None:
        """Test streaming for large files (FR-021)."""
        large_file = temp_project_dir / "large.py"
        with open(large_file, "w", encoding="utf-8") as handle:
            for i in range(200000):
                handle.write(f"# Line {i}\n")

        chunks = 
            list(FileRepository.stream_file_chunks(large_file, chunk_size=65536))
        assert len(chunks) > 1


    def test_git_integration(self, temp_project_dir: Path) -> None:
        """Test Git integration."""
        GitRepository(temp_project_dir).init_repo()

        test_file = temp_project_dir / "test.py"
        test_file.write_text("# Test")

        git = GitRepository(temp_project_dir)
        git.stage_file(test_file)
        success = git.commit("Initial commit")

        assert success


    def test_no_file_limits(self, temp_project_dir: Path) -> None:
        """Test handling of unlimited files (FR-090, FR-021)."""
        for i in range(500):
            (temp_project_dir / f"file{i:04d}.py").write_text(f"# File {i}")

        files = FileRepository.list_files(temp_project_dir, "*.py")
        assert len(files) == 500




class TestSecurityGuarantees:
    """Test security and compliance guarantees."""


    def test_zero_telemetry_hardcoded(self, 
        settings_repo: SettingsRepository) -> None:
        """CRITICAL: Telemetry hardcoded false."""
        settings_repo.set("security.telemetry_enabled", True)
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
        large_file = temp_project_dir / "large.py"
        with open(large_file, "w", encoding="utf-8") as handle:
            for i in range(1000000):
                handle.write(f"# Line {i}\n")

        start = time.time()
        chunks = list(FileRepository.stream_file_chunks(large_file))
        elapsed = time.time() - start

        assert chunks
        assert elapsed < 2.0


    def test_many_files_indexing(self, temp_project_dir: Path) -> None:
        """Test indexing large projects meets targets."""
        for i in range(1000):
            (temp_project_dir / f"file{i:04d}.py").write_text(f"# File {i}")

        indexer = SymbolIndexer(temp_project_dir)

        start = time.time()
        indexer.index_project()
        elapsed = time.time() - start

        assert elapsed < 1.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
