# PitViper Installation Guide

## System Requirements

### Minimum
- **Python 3.11** or later (3.12+ recommended)
- **200 MB** disk space
- **2 GB** RAM
- **Git** 2.0+ (for git features)

### Supported Platforms
- ✅ **Windows 10/11** (x64)
- ✅ **macOS 13+** (Intel & Apple Silicon)
- ✅ **Linux** (Ubuntu 22.04+, Fedora 40+, RHEL 8+, Debian 12+)

---

## Installation Steps

### 1. Install Python 3.11+

#### Windows
Download from https://www.python.org/downloads/ and ensure:
- ✅ "Add Python to PATH" is checked
- ✅ "Install pip" is checked

#### macOS
```bash
brew install python@3.12
```

#### Linux
```bash
# Ubuntu/Debian
sudo apt update && sudo apt install python3.12 python3.12-venv python3-pip

# Fedora
sudo dnf install python3.12 python3-pip

# RHEL/CentOS
sudo yum install python3.12 python3-pip
```

### 2. Clone or Download PitViper

```bash
git clone https://github.com/pitviper-ide/pitviper.git
cd pitviper
```

Or download the ZIP and extract it.

### 3. Create a Virtual Environment (Recommended)

```bash
python -m venv venv

# Activate it:
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 4. Install Dependencies

```bash
pip install --upgrade pip setuptools wheel

# Install PitViper + all dependencies
pip install -r requirements.txt

# Optional: Install development dependencies
pip install -r requirements.txt -e ".[dev]"
```

### 5. Verify Installation

```bash
python -m pitviper --version
```

Should output: `PitViper IDE v1.0.0`

---

## Troubleshooting Installation

### Issue: "Python not found" or "python3: command not found"

**Windows**: Make sure Python is added to PATH. Run `python --version` in CMD.

**macOS/Linux**:
```bash
python3 --version
# If needed, create an alias:
alias python=python3
```

### Issue: "ModuleNotFoundError: No module named 'PySide6'"

Your pip might be broken. Try:
```bash
pip install --upgrade --force-reinstall PySide6
```

### Issue: "No module named 'tomli'" (Python < 3.11)

```bash
pip install tomli
```

### Issue: "LSP not found" (IDE runs but code completion doesn't work)

```bash
pip install python-lsp-server python-lsp-ruff pylsp-mypy
```

### Issue: "Git integration not working"

Ensure Git is installed:
```bash
git --version  # Should print a version

# If not installed:
# Windows: https://git-scm.com/download/win
# macOS: brew install git
# Linux: sudo apt install git (or dnf, yum)
```

---

## Running PitViper

After installation, start the IDE:

```bash
# From the pitviper directory:
python -m pitviper

# Or if installed via pip install -e .:
pitviper
```

The IDE will open in a new window.

---

## Optional: Install from Source (Development)

If you want to contribute or use the latest development version:

```bash
git clone https://github.com/pitviper-ide/pitviper.git
cd pitviper

# Install in editable mode
pip install -e .

# Install development tools
pip install -e ".[dev]"

# Run tests
pytest

# Start IDE
python -m pitviper
```

---

## First Run

On first launch:

1. PitViper will create `~/.config/pitviper/` (or `%APPDATA%\pitviper\` on Windows)
2. A default `settings.toml` will be created
3. The main window will open with an empty editor

Try:
- **File** → **Open Project** to open a Python project
- **File** → **Open File** to open a `.py` file
- Double-click a file in the file explorer to edit it

---

## Configuration

Settings are in `~/.config/pitviper/settings.toml`. Edit manually or use the UI (coming in v1.1).

Default configuration covers most use cases. Key settings:

```toml
[editor]
font_family = "Cascadia Code"
font_size = 13
tab_size = 4

[lsp]
enabled = true

[privacy]
telemetry = false
```

---

## Uninstalling

```bash
# If using virtual environment:
deactivate
rm -rf venv

# Remove PitViper:
pip uninstall pitviper

# Remove config (optional):
# Linux/macOS: rm -rf ~/.config/pitviper
# Windows: rmdir %APPDATA%\pitviper
```

---

## Getting Help

- 📖 **Documentation**: https://docs.pitviper.dev
- 🐛 **Report bugs**: https://github.com/pitviper-ide/pitviper/issues
- 💬 **Ask questions**: https://github.com/pitviper-ide/pitviper/discussions
- 📧 **Contact**: team@pitviper.dev

---

## Next Steps

Once installed, see [QUICKSTART.md](QUICKSTART.md) for your first project setup.
