#!/bin/bash
# Setup script for Karaoke Maker

set -e

echo "========================================="
echo "Karaoke Maker - Setup Script"
echo "========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Found Python $python_version"

# Check if FFmpeg is installed
echo ""
echo "Checking for FFmpeg..."
if command -v ffmpeg &> /dev/null; then
    ffmpeg_version=$(ffmpeg -version 2>&1 | head -n1)
    echo "✓ $ffmpeg_version"
else
    echo "✗ FFmpeg not found!"
    echo ""
    echo "Please install FFmpeg:"
    echo "  Ubuntu/Debian: sudo apt install ffmpeg"
    echo "  Fedora: sudo dnf install ffmpeg"
    echo "  macOS: brew install ffmpeg"
    exit 1
fi

# Create virtual environment
echo ""
echo "Creating virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✓ Virtual environment created"
else
    echo "✓ Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo ""
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo ""
echo "Installing dependencies (this may take a while)..."
pip install -r requirements.txt

# Create default background
echo ""
echo "Creating default background image..."
python3 create_default_background.py

# Create output directory
mkdir -p output

echo ""
echo "========================================="
echo "Running verification tests..."
echo "========================================="
python3 test_setup.py

echo ""
echo "========================================="
echo "Setup complete!"
echo "========================================="
echo ""
echo "To run the application:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Run: python main.py"
echo ""
echo "Or simply run: ./run.sh"
echo ""
echo "Optional: For high-quality vocal separation,"
echo "install Demucs (requires system dependencies):"
echo "  Ubuntu/Debian: sudo apt install lame liblame-dev"
echo "  Fedora: sudo dnf install lame lame-devel"
echo "  macOS: brew install lame"
echo "  Then: pip install lameenc && pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs"
echo ""
