# PitViper Quick Start

**Get productive in 5 minutes!** 🚀

---

## Step 1: Start PitViper

```bash
python -m pitviper
```

A window will open. You're now in the editor!

---

## Step 2: Open a Project

1. **File** → **Open Project**
2. Select a Python project folder (e.g., `~/projects/my-app`)
3. Click **Open**

The file explorer will populate on the left showing your project structure.

---

## Step 3: Open a File

**Option A**: Double-click a file in the explorer on the left

**Option B**: Press **Ctrl+P** (Quick Open) and type a filename

**Option C**: **File** → **Open File**

Your file will appear in the code editor.

---

## Step 4: Edit & Save

- Type your Python code
- **Syntax highlighting** happens automatically
- Press **Ctrl+S** to save
- Red squiggly lines = errors/warnings (hover for details)

---

## Step 5: Run Your Code

1. Make sure your file is open
2. Click the **▶️ Run** button in the toolbar (or press F5)
3. Output appears in the **Terminal** tab at the bottom

Example:
```python
# hello.py
print("Hello from PitViper!")
```

Run it → Terminal shows: `Hello from PitViper!`

---

## Key Shortcuts

| Shortcut | Action |
|----------|--------|
| **Ctrl+P** | Quick open file |
| **Ctrl+S** | Save |
| **Ctrl+Z** | Undo |
| **Ctrl+Shift+Z** | Redo |
| **Ctrl+/** | Toggle comment (coming M2) |
| **F12** | Go to definition |
| **Shift+F12** | Find all references |
| **Ctrl+`** | Toggle terminal |
| **Tab** / **Shift+Tab** | Indent / dedent |
| **Ctrl+X/C/V** | Cut / copy / paste |

---

## Using Git

The **Git** panel (right side) shows your repository status.

### Making a Commit

1. Make changes to files
2. In the **Git** panel, double-click files to **stage** them
3. Type a commit message in the text box
4. Click **Commit**

### Checking Status
- **Green** files = staged (ready to commit)
- **Orange** files = modified (not staged)
- **Gray** files = untracked (new files)

---

## Using the Terminal

The embedded terminal lets you run shell commands without leaving PitViper.

### Run a Python Script
```bash
python my_script.py
```

### Install a Package
```bash
pip install requests
```

### Run Tests
```bash
pytest
```

### Use Git Commands
```bash
git log
git status
git branch -a
```

The terminal supports **ANSI colours** (all terminal output looks pretty!).

---

## Code Completion & Intelligence

As you type, PitViper suggests completions powered by **Language Server Protocol (LSP)**.

### Getting Suggestions
1. Type: `import os`
2. Type: `os.` ← A menu appears!
3. Arrow keys to select, Enter to insert
4. **Hover** over a suggestion to see docs

### Go to Definition
1. Position your cursor on a function/variable name
2. Press **F12**
3. Jumps to the definition

### Find All References
1. Position cursor on a symbol
2. Press **Shift+F12**
3. All usages are highlighted

---

## Customization

Settings are in `~/.config/pitviper/settings.toml`.

Edit this file to change:

```toml
[editor]
font_size = 14          # Make text larger
tab_size = 2            # Use 2-space indents

[lsp]
enabled = true          # Enable/disable smart features

[privacy]
telemetry = false       # Always disabled by default
```

Restart PitViper for changes to take effect.

---

## Troubleshooting

### Code completion not working
- Make sure `[lsp]` is enabled in settings
- Try restarting the IDE
- Check terminal for LSP errors

### Terminal not showing output
- Click the **Terminal** tab at the bottom
- Make sure `TERM=xterm-256color` is set (Linux/macOS)

### File explorer not showing files
- Click **File** → **Open Project** again
- Make sure the folder is a valid Python project

### IDE is slow
- Close unused files (clicking X on tabs)
- For very large projects (10k+ files), LSP indexing may take a moment

---

## What's Next?

- 📖 Read the full [README.md](README.md) for complete features
- 🔧 Check [INSTALL.md](INSTALL.md) if you have installation issues
- 🐛 Report bugs on GitHub: https://github.com/pitviper-ide/pitviper/issues
- 🌟 Star the repo if you like it!

---

## Tips & Tricks

### Zen Mode (Coming M2)
Hides all panels for distraction-free coding.

### Split Editor (Coming M2)
Open two files side-by-side.

### Multi-file Search (Coming M2)
Find text across your entire project.

### Integrated Debugger (Coming M2)
Set breakpoints and step through your code.

### Unit Test Runner (Coming M2)
Run pytest with a visual UI.

---

## Feedback

PitViper is actively developed. Your feedback helps!

- 💭 Have an idea? Post on GitHub Discussions
- 🐛 Found a bug? Open a GitHub Issue
- ❤️ Enjoying it? Give us a star!

**Happy coding! 🐍**
