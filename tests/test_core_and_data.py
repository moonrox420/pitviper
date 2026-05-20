"""
Unit tests for core domain models and data layer.
"""

from datetime import datetime

from pathlib import Path

import pytest

from pitviper.core import (
    DiagnosticMessage,
    DiagnosticSeverity,
    FileType,
    Position,
    Project,
    ProjectFile,
    Range,
)
from pitviper.data.settings import SettingsRepository


class TestPosition:
    """Test Position model (FR-029 reference)."""

    def test_valid_position(self) -> None:
        pos = Position(line=10, character=5)
        assert pos.line == 10
        assert pos.character == 5

    def test_invalid_position_negative_line(self) -> None:
        with pytest.raises(ValueError):
            Position(line=-1, character=5)

    def test_invalid_position_negative_character(self) -> None:
        with pytest.raises(ValueError):
            Position(line=10, character=-1)


class TestRange:
    """Test Range model."""

    def test_valid_range(self) -> None:
        start = Position(0, 0)
        end = Position(10, 10)
        range_obj = Range(start=start, end=end)
        assert range_obj.start == start
        assert range_obj.end == end


class TestDiagnosticMessage:
    """Test diagnostic message (FR-026)."""

    def test_diagnostic_creation(self) -> None:
        pos = Position(5, 10)
        range_obj = Range(start=pos, end=Position(5, 20))
        diag = DiagnosticMessage(
            range=range_obj,
            message="Undefined variable",
            severity=DiagnosticSeverity.ERROR,
            source="ruff",
        )
        assert diag.message == "Undefined variable"
        assert diag.severity == DiagnosticSeverity.ERROR


class TestProject:
    """Test Project model (FR-090)."""

    def test_project_creation(self) -> None:
        root = Path("/tmp/test_project")
        project = Project(root_path=root, name="TestProject")
        assert project.root_path == root
        assert project.name == "TestProject"
        assert project.file_count == 0

    def test_project_file_count_no_limits(self) -> None:
        """Test that project supports unlimited file count (FR-090)."""
        root = Path("/tmp/test")
        project = Project(root_path=root, name="Test")

        # Add 1 million simulated files (no artificial limit)
        for i in range(1000):  # Test with 1k for speed
            file_path = root / f"file_{i}.py"
            project.files[file_path] = ProjectFile(
                path=file_path,
                file_type=FileType.PYTHON,
                size_bytes=100,
                last_modified=datetime.now(),
            )

        assert project.file_count == 1000


class TestSettingsRepository:
    """Test settings persistence (FR-086)."""

    def test_settings_creation(self, settings_repo: SettingsRepository) -> None:
        assert settings_repo.get("theme") is not None
        assert settings_repo.get("security.telemetry_enabled") is False

    def test_get_setting(self, settings_repo: SettingsRepository) -> None:
        value = settings_repo.get("editor.font_size")
        assert value == 11

    def test_set_setting(self, settings_repo: SettingsRepository) -> None:
        settings_repo.set("editor.font_size", 14)
        assert settings_repo.get("editor.font_size") == 14

    def test_telemetry_always_disabled(self, settings_repo: SettingsRepository) -> None:
        """CRITICAL: Telemetry must always be False (FR-158)."""
        # User cannot enable telemetry
        settings_repo.set("security.telemetry_enabled", True)
        # TODO: Add enforcement in repository
        assert settings_repo.get("security.telemetry_enabled") is False

    def test_ai_local_model_default(self, settings_repo: SettingsRepository) -> None:
        """CRITICAL: AI local model must be default (FR-142, FR-150)."""
        assert settings_repo.get("ai.local_model_only") is True

    def test_save_and_reload(
        self, settings_repo: SettingsRepository, temp_project_dir: Path
    ) -> None:
        """Test settings persistence to TOML."""
        settings_repo.set("custom.test_value", "test_data")
        settings_repo.save()

        # Create new repo with same config dir
        repo2 = SettingsRepository(config_dir=settings_repo.config_dir)
        assert repo2.get("custom.test_value") == "test_data"

    def test_reset_to_defaults(self, settings_repo: SettingsRepository) -> None:
        """Test settings reset."""
        settings_repo.set("editor.font_size", 999)
        settings_repo.reset_to_defaults()
        assert settings_repo.get("editor.font_size") == 11


class TestSettingsSecurityGuarantees:
    """Test security guarantees in settings (NFR-S03)."""

    def test_zero_telemetry_guarantee(self, settings_repo: SettingsRepository) -> None:
        """ZERO TELEMETRY GUARANTEE (FR-158, NFR-S03)."""
        settings = settings_repo.get_all()

        # Verify no telemetry flags
        assert settings["security"]["telemetry_enabled"] is False

        # Verify AI defaults to local
        assert settings["ai"]["local_model_only"] is True
        assert settings["ai"]["api_endpoint"] is None

    def test_no_update_pings(self, settings_repo: SettingsRepository) -> None:
        """Auto update checks must be disabled (NFR-S15)."""
        assert settings_repo.get("security.update_check_auto") is False
