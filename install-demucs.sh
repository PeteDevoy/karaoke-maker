#!/bin/bash
# Quick installation script for Demucs vocal separation

set -e

echo "========================================="
echo "Demucs Installation for Karaoke Maker"
echo "========================================="
echo ""
echo "This will install Demucs for true karaoke (instrumental-only backing tracks)"
echo ""

# Detect OS
if [ -f /etc/arch-release ]; then
    OS="arch"
elif [ -f /etc/debian_version ]; then
    OS="debian"
elif [ -f /etc/fedora-release ]; then
    OS="fedora"
else
    OS="unknown"
fi

echo "Detected OS: $OS"
echo ""

# Install system dependencies
echo "Step 1: Installing system dependencies..."
case $OS in
    arch)
        echo "Running: sudo pacman -S lame base-devel"
        sudo pacman -S --needed lame base-devel
        ;;
    debian)
        echo "Running: sudo apt install lame liblame-dev build-essential"
        sudo apt update
        sudo apt install -y lame liblame-dev build-essential
        ;;
    fedora)
        echo "Running: sudo dnf install lame lame-devel gcc gcc-c++ make"
        sudo dnf install -y lame lame-devel gcc gcc-c++ make
        ;;
    *)
        echo "Unknown OS. Please install 'lame' and build tools manually."
        exit 1
        ;;
esac

echo ""
echo "Step 2: Activating virtual environment..."
if [ ! -d "venv" ]; then
    echo "Error: Virtual environment not found!"
    echo "Please run ./setup.sh first"
    exit 1
fi

source venv/bin/activate

echo ""
echo "Step 3: Upgrading pip and setuptools..."
pip install --upgrade pip setuptools wheel

echo ""
echo "Step 4: Installing Demucs dependencies (skipping lameenc)..."
pip install dora-search einops julius diffq openunmix

echo ""
echo "Step 5: Installing Demucs without dependencies..."
echo "Note: Skipping lameenc - Demucs will use WAV output instead of MP3"
pip install --no-deps git+https://github.com/facebookresearch/demucs#egg=demucs

echo ""
echo "Step 6: Verifying installation..."
if python -c "import demucs" 2>/dev/null; then
    echo "✓ Demucs installed successfully!"
else
    echo "✗ Demucs installation failed"
    exit 1
fi

echo ""
echo "========================================="
echo "Installation Complete!"
echo "========================================="
echo ""
echo "Demucs is now installed and ready to use!"
echo ""
echo "Next time you run the app, it will:"
echo "  1. Separate vocals from music (takes 2-3 min)"
echo "  2. Create true karaoke videos with instrumental-only audio"
echo "  3. No vocals in the background!"
echo ""
echo "Run the app with: ./run-cpu.sh"
echo ""
