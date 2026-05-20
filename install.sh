#!/bin/bash
# PitViper Installation Script (macOS/Linux)

set -e

echo "========================================"
echo "  PitViper IDE — Installation Script"
echo "========================================"
echo ""

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✓ Python version: $python_version"

# Create virtual environment
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip setuptools wheel

# Install dependencies
echo "Installing PitViper and dependencies..."
pip install -r requirements.txt

echo ""
echo "========================================"
echo "  ✅ Installation Complete!"
echo "========================================"
echo ""
echo "To start PitViper, run:"
echo "  source venv/bin/activate"
echo "  python -m pitviper"
echo ""
echo "Or use the Makefile:"
echo "  make run"
echo ""
