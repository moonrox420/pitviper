# Contributing to PitViper

Thank you for your interest in contributing to PitViper! This document provides guidelines and instructions for contributing.

## Code of Conduct

Be respectful, inclusive, and professional in all interactions.

## How to Contribute

### Reporting Bugs

1. Check [existing issues](https://github.com/pitviper-ide/pitviper/issues)
2. Open a new issue with:
   - Clear title and description
   - Steps to reproduce
   - Expected vs. actual behavior
   - Python version and OS
   - Error logs/tracebacks

### Suggesting Features

1. Check [GitHub Discussions](https://github.com/pitviper-ide/pitviper/discussions)
2. Open a discussion or issue with:
   - Clear use case
   - Why it's needed
   - Proposed solution (if any)

### Submitting Code

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes following the code style (ruff format)
4. Add tests for new functionality
5. Update documentation
6. Commit with clear messages: `git commit -m "feat: description"`
7. Push to your fork
8. Open a Pull Request

## Development Setup

```bash
# Clone your fork
git clone https://github.com/YOUR-USERNAME/pitviper.git
cd pitviper

# Create virtual environment
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install in development mode
make dev

# Run tests
make test

# Format code
make format
```

## Code Style

- **Python**: Follow PEP 8
- **Formatter**: ruff format
- **Linter**: ruff check
- **Type hints**: Use throughout
- **Comments**: Explain *why*, not *what*

## Testing

- Write tests for new features
- Maintain 75%+ code coverage
- Run: `pytest tests/ -v`

## Documentation

- Update docstrings (Google style)
- Update README.md if user-facing
- Update BUGFIX_AUDIT.md if fixing bugs
- Add architectural notes for significant changes

## Commit Messages

Follow conventional commits:
- `feat: Add new feature`
- `fix: Fix a bug`
- `docs: Update documentation`
- `test: Add tests`
- `refactor: Refactor code`
- `perf: Performance improvement`

## Pull Request Process

1. Update branch with latest main: `git rebase origin/main`
2. Ensure all tests pass: `make test`
3. Run linter: `make lint`
4. Fill PR template completely
5. Link related issues
6. Request review from maintainers

## Roadmap & Milestones

See [PROJECT_MANIFEST.txt](PROJECT_MANIFEST.txt) for the full roadmap:
- **M1** (✅ Complete) — Core IDE
- **M2** (In Progress) — Debugger, Tests, Git
- **M3** — Refactoring, Plugins
- **M4** — Ecosystem, Enterprise
- **M5** — Excellence, v1.0 Release

## Areas Looking for Help

- **Tests**: Unit & integration test coverage
- **Documentation**: Expand API docs, examples
- **Accessibility**: WCAG 2.1 AA compliance
- **Performance**: Optimization & profiling
- **Plugins**: First-party plugin examples
- **Localization**: i18n & translations

## Questions?

- 📖 Check [README.md](README.md)
- 💬 Open a GitHub Discussion
- 📧 Email: team@pitviper.dev

Thank you for contributing! 🚀
