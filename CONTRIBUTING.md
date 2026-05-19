# Contributing to PitViper

Thank you for helping build the IDE Python deserves!

## Code of Conduct

- Be respectful and constructive
- Focus on code quality and user impact
- Assume good intent

## Before You Contribute

1. **Check open issues** - avoid duplicate work
2. **Read the architecture docs** - understand MVVM pattern
3. **Understand the mission** - zero cloud, zero telemetry, no limits

## The Inviolable Rules

These are non-negotiable:

1. **ZERO TELEMETRY**: Never add analytics, crash reporting, version pings, or usage tracking
2. **ZERO CLOUD**: All features must work completely offline
3. **NO ARTIFICIAL LIMITS**: Don't add file size, file count, or symbol index caps
4. **PURE PYTHON**: No non-Python runtime dependencies (no Node.js, no Electron, no Rust FFI)

If your PR violates these, it will be rejected immediately.

## Setup Development Environment

```bash
# Clone the repo
git clone https://github.com/pitviper/pitviper.git
cd pitviper

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install in dev mode with all dependencies
pip install -e ".[dev]"

# Install pre-commit hooks (optional)
pre-commit install
```

## Making Changes

### 1. Create a branch

```bash
git checkout -b feature/your-feature-name
```

Use prefixes:
- `feature/` - new features
- `fix/` - bug fixes
- `refactor/` - code refactoring
- `docs/` - documentation
- `test/` - tests

### 2. Follow the architecture

**Domain layer** (`core/`):
- Pure business logic
- Zero Qt dependencies
- Zero external dependencies (except stdlib)
- Fully testable without GUI

Example:
```python
# ✅ GOOD: Pure domain model
@dataclass
class Symbol:
    name: str
    file_path: Path
    range: Range

# ❌ BAD: Qt dependency in domain
@dataclass
class Symbol:
    name: str
    qt_pos: QTextCursor  # NO!
```

**Data layer** (`data/`):
- Repositories and service adapters
- File I/O, LSP communication, Git
- Local-only (no remote APIs)
- Handles "no limits" requirements

Example:
```python
# ✅ GOOD: Streaming for large files
def stream_file_chunks(path: Path) -> Iterator[str]:
    with open(path, "r") as f:
        while True:
            chunk = f.read(65536)  # 64KB chunks
            if not chunk:
                break
            yield chunk

# ❌ BAD: Loading entire file
def read_file(path: Path) -> str:
    return open(path).read()  # Fails on 1GB files!
```

**ViewModel layer** (`viewmodels/`):
- Presentation logic
- Qt-aware but not Qt-rendering
- Observable state for UI binding

**View layer** (`ui/`):
- Pure PySide6 widgets
- Observes ViewModels
- Emits user actions

### 3. Write tests

```bash
# Test your code
pytest tests/test_your_feature.py -v

# Check coverage
pytest tests/test_your_feature.py --cov=src/pitviper

# Run offline tests
pytest tests/ -m "offline"
```

**Coverage target**: 80%+ (enforced in CI)

**Test markers**:
- `@pytest.mark.unit` - Unit tests (no Qt)
- `@pytest.mark.integration` - Integration tests
- `@pytest.mark.ui` - Widget tests (require Qt)
- `@pytest.mark.offline` - Offline/air-gap tests
- `@pytest.mark.slow` - Large-file or perf tests

### 4. Security checklist

Before submitting:

```bash
# Lint
ruff check src tests

# Type check (strict)
mypy src/pitviper

# Security audit
bandit -r src/pitviper

# Manual checks
grep -r "telemetry\|analytics\|import requests\|import http" src/
grep -r "cloud\|remote server\|API key" src/
```

**REJECT if**:
- Contains any telemetry code
- Makes network calls without explicit offline fallback
- Requires account creation or login
- Has non-Python runtime dependencies

### 5. Documentation

Update docs for new features:

```
docs/
├── architecture/        # Design decisions
├── features/           # Feature documentation
├── api/               # Plugin API docs (M3+)
└── government/        # Compliance docs
```

## Submitting a Pull Request

1. **Push your branch**
   ```bash
   git push origin feature/your-feature-name
   ```

2. **Open PR** with:
   - Clear title (e.g., "Add streaming file reader for files > 1GB")
   - Description of changes
   - Link to related issues
   - Verification that tests pass
   - Confirmation of no telemetry/cloud code

3. **PR Title Convention**
   ```
   [Component] Brief description
   
   [editor] Add multi-cursor support
   [lsp] Fix completion timeout
   [security] Remove telemetry imports
   ```

4. **CI must pass**:
   - ✅ Lint (ruff)
   - ✅ Type check (mypy)
   - ✅ Tests (pytest)
   - ✅ Coverage (80%+)
   - ✅ Security (bandit)
   - ✅ No telemetry code

5. **Review process**:
   - Architecture review (MVVM compliance)
   - Security review (zero telemetry, offline)
   - Code quality review
   - Test coverage review

## Example: Adding a Feature

### Scenario: Add file encoding detection (FR-014)

**Step 1: Domain model** (`core/__init__.py`)
```python
# Already exists, no changes needed
```

**Step 2: Data layer** (`data/filesystem.py`)
```python
def detect_encoding(path: Path) -> str:
    """Detect file encoding."""
    # Pure logic, no dependencies
```

**Step 3: Tests** (`tests/test_filesystem.py`)
```python
def test_detect_encoding(file_repo):
    encoding = file_repo.detect_encoding(sample_file)
    assert encoding in ["utf-8", "latin-1"]
```

**Step 4: ViewModel** (`viewmodels/editor.py`)
```python
def open_file(self, path: Path) -> None:
    encoding = self.file_repo.detect_encoding(path)
    self.current_encoding = encoding
    # Update state
```

**Step 5: UI** (`ui/editor.py`)
```python
def on_file_opened(self):
    encoding = self.editor_vm.current_encoding
    self.encoding_label.setText(encoding)
```

## Performance & No-Limits

Every feature must be evaluated for:

1. **File size**: Will this fail on 1GB files?
2. **File count**: Will this fail on 100k files?
3. **Memory**: Does this load everything into RAM?
4. **Startup time**: Does this slow cold start?

If uncertain, ask in the issue!

## Documentation Standards

All public modules need docstrings:

```python
"""
Module description.
Related functional requirements: FR-001, FR-002
"""

class MyClass:
    """Class description."""
    
    def my_method(self) -> str:
        """Method description.
        
        Returns:
            Description of return value.
        """
```

## Getting Help

- 💬 **Questions**: GitHub Discussions
- 🐛 **Bugs**: GitHub Issues
- 🏗️ **Architecture**: Check ADRs in `docs/adr/`
- 📖 **Docs**: Read `README.md` and `CONTRIBUTING.md`

---

**Thank you for making PitViper better!**
