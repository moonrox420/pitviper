from pathlib import Path
import tempfile

import pytest

from pitviper.data.filesystem import FileRepository
from pitviper.data.settings import SettingsRepository




"""
Test configuration and fixtures for pytest.
Testing pyramid: unit > integration > UI > E2E.
Target: 90% coverage by v1.0.
"""


@pytest.fixture

def temp_project_dir() -> Path:
    """Create temporary project directory for testing."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture

def settings_repo(temp_project_dir: Path) -> SettingsRepository:
    """Create isolated settings repository for testing."""
    repo = SettingsRepository(config_dir=temp_project_dir / "config")
    return repo


@pytest.fixture

def file_repo() -> FileRepository:
    """Create file repository for testing."""
    return FileRepository()


@pytest.fixture

def sample_python_file(temp_project_dir: Path) -> Path:
    """Create sample Python file for testing."""
    file_path = temp_project_dir / "sample.py"
    file_path.write_text("""


def hello_world():
    '''A simple greeting function.'''
    return "Hello, PitViper!"





class SampleClass:
    def __init__(self, name: str):
        self.name = name



    def greet(self) -> str:
        return f"Hello, {self.name}!"
""")
    return file_path
