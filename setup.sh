#!/bin/bash

# Personal Ebook OCR Exporter setup script
# This script sets up the Python environment and installs all dependencies

set -e  # Exit on error

echo "╔══════════════════════════════════════════════════════════╗"
echo "║          Personal Ebook OCR Exporter - Setup            ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed."
    echo "Please install Python 3.8 or higher and try again."
    exit 1
fi

PYTHON_VERSION=$(python3 --version | cut -d' ' -f2)
echo "✓ Found Python $PYTHON_VERSION"
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
echo "✓ Virtual environment created"
echo ""

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"
echo ""

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip --quiet
echo "✓ pip upgraded"
echo ""

# Install dependencies
echo "Installing Python dependencies..."
echo "(This may take a few minutes, especially manga-ocr)"
pip install -r requirements.txt
echo "✓ Python dependencies installed"
echo ""

# Install Playwright browsers
echo "Installing Playwright browsers..."
playwright install chromium
echo "✓ Playwright browsers installed"
echo ""

echo "╔══════════════════════════════════════════════════════════╗"
echo "║                 Setup Complete! 🎉                       ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""
echo "Next steps:"
echo "1. Activate the virtual environment:"
echo "   source venv/bin/activate"
echo ""
echo "2. Start Chrome with remote debugging:"
echo "   /Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222"
echo ""
echo "3. Navigate to your content in the browser"
echo ""
echo "4. Run the scanner:"
echo "   python scanner.py"
echo ""
echo "See README.md for detailed instructions."
