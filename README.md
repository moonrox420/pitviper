# PitViper IDE

**The Pure-Python IDE That Plays No Games.**

> 100% Local • Zero Cloud • Zero Telemetry • No Limits

![GitHub Stars](https://img.shields.io/github/stars/pitviper/pitviper?style=flat-square)
![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)
![Python 3.12+](https://img.shields.io/badge/Python-3.12+-blue.svg)
![STIG Ready](https://img.shields.io/badge/STIG-Ready-green.svg)
![Zero Telemetry](https://img.shields.io/badge/Telemetry-Zero-brightgreen.svg)

## Mission

PitViper is a full-stack, enterprise-grade Integrated Development Environment built entirely in pure Python using PySide6. It handles every domain Python can touch—web backends, desktop applications, data science, machine learning, automation, game development, and systems programming—without compromise, without Electron, without Node, and without any cloud dependency whatsoever.

### Core Principles

- **Pure Python**: Everything is Python. No Electron, no Node.js, no Rust FFI bridges.
- **100% Local**: No feature requires an internet connection. No data leaves your machine without explicit action.
- **Zero Telemetry**: No analytics, no crash reports, no version pings. Enforced architecturally.
- **No Artificial Limits**: Open files of any size (1 KB to 1 GB+), index projects with millions of files.
- **Government Ready**: STIG-compliant, air-gap deployable, no phone-home behavior.

## Features (M1 - Foundation)

### Implemented (v0.1.0)

- ✅ QScintilla-based editor with syntax highlighting
- ✅ Multi-cursor support
- ✅ Code folding for classes, functions, docstrings
- ✅ Line numbers and gutter icons for errors/warnings
- ✅ Local project management (no file count or size limits)
- ✅ File explorer with unlimited project size
- ✅ Settings system (TOML-based, local-only)
- ✅ ZERO telemetry guarantee
- ✅ MVVM + Clean Architecture
- ✅ Comprehensive test suite (80%+ coverage)

### Coming Soon

**M2 (Intelligence)**: LSP, AI (local), Git integration, debugger
**M3 (Power)**: Advanced refactoring, plugin system, async debugging
**M4 (Ecosystem)**: Domain-specific plugins, enterprise features
**M5 (Excellence)**: Performance, accessibility, 1.0 stable release

## Quick Start

### Installation (Development)

```bash
git clone https://github.com/pitviper/pitviper.git
cd pitviper

# Create virtual environment
python -m venv .venv
source venv/bin/activate  # On linux/git bash
.\.venv\Scripts\Activate.ps1 # On windows 

# Install in development mode
pip install -e .
pip install -e ".[dev]"
pip install -r requirements.txt
python -c "import pitviper; print(pitviper.__version__)"

# Run tests
pytest tests/ -v

# Start the IDE
python -m pitviper.app.main
```

### System Requirements

- **Python**: 3.12 or later
- **OS**: Windows 10/11, macOS 13+, Ubuntu 22.04+
- **Memory**: 2GB minimum (4GB+ recommended)
- **Disk**: 500MB for installation + dependencies

## Architecture

PitViper follows MVVM (Model-View-ViewModel) + Clean Architecture:

```
┌─ Domain Layer (core/)
│  ├─ Models: Project, File, Symbol, DebugSession
│  └─ Use Cases: OpenProject, ExecuteLSP, RunDebugger
│
├─ Data Layer (data/)
│  ├─ FileRepository: Streaming I/O, no size limits
│  ├─ LSPClient: Language Server Protocol
│  ├─ GitRepository: Version control
│  └─ AIProvider: Local model adapters
│
├─ ViewModel Layer (viewmodels/)
│  ├─ AppViewModel: Overall state management
│  ├─ EditorViewModel: Editor state and commands
│  └─ DebuggerViewModel: Debug session state
│
└─ View Layer (ui/)
   ├─ Editor: QScintilla wrapper
   ├─ Terminal: VT100 emulator
   ├─ Project Explorer: File tree
   └─ Panels: Git, Debugger, AI, etc.
```

**Key property**: Domain layer has zero dependencies on Qt or external libraries.

## Zero Telemetry Guarantee

PitViper enforces ZERO telemetry at multiple levels:

1. **Settings Default**: `telemetry_enabled = False` (hardcoded)
2. **Code-Level**: No telemetry imports (verified in CI)
3. **Network-Level**: Offline mode disables all outbound connections
4. **Audit Trail**: Enterprise mode logs only local actions

**You own your data. Period.**

## No File Size Limits

- **Files**: Open and edit files from 1 KB to 1 GB+ using streaming
- **Projects**: Index projects with 10, 100k, or 1M+ files
- **Symbols**: Parse and navigate unlimited symbol depth
- **Search**: Project-wide search across entire codebase

## Development

### Running Tests

```bash
# All tests
pytest tests/ -v

# Unit tests only
pytest tests/ -m "unit" -v

# With coverage
pytest tests/ --cov=src/pitviper --cov-report=html

# Offline mode (no network)
pytest tests/ -m "offline" -v

# Large file tests (slow)
pytest tests/ -m "slow" -v
```

### Code Quality

```bash
# Linting
ruff check src tests

# Type checking (strict)
mypy src/pitviper

# Security audit
bandit -r src/pitviper

# All checks
make check  # (coming soon)
```

### Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines.

## Roadmap

| Milestone | Timeline | Focus |
|-----------|----------|-------|
| **M1** | Mo 1-3 | Core IDE, editor, terminal, project explorer |
| **M2** | Mo 4-6 | LSP, AI (local), Git integration |
| **M3** | Mo 7-10 | Refactoring, debugging, plugin system |
| **M4** | Mo 11-15 | Domain plugins, enterprise features |
| **M5** | Mo 16-20 | Performance, accessibility, v1.0 stable |

## Government & Enterprise

PitViper is designed for regulated environments:

- ✅ **Air-Gap Ready**: Fully functional without internet
- ✅ **STIG Compliant**: Hardened for government deployment
- ✅ **CAC/PIV Support**: Smart card authentication for Git (M3)
- ✅ **SBOM Included**: SPDX 2.3 + CycloneDX on every release
- ✅ **Audit Logging**: Enterprise mode logs all plugin actions
- ✅ **Zero Phone-Home**: No automatic update checks

See [docs/government-compliance.md](docs/government-compliance.md) for details.

## License

MIT License - See [LICENSE](LICENSE)

## Contact

- 🌐 Website: https://pitviper.dev
- 📧 Email: dev@pitviper.dev
- 💬 Discussions: GitHub Discussions
- 🐛 Issues: GitHub Issues

---

**Built by developers, for developers. No compromises. No bloat. No excuses.**
