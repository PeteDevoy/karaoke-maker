# Installing Demucs for Vocal Separation

⚠️ **IMPORTANT**: Without Demucs, your karaoke videos will have **vocals in the background music**. This defeats the purpose of karaoke!

Demucs separates vocals from music to create a true instrumental backing track.

## Why Install Demucs?

**Without Demucs**: ❌
- Karaoke video has vocals in background (not real karaoke!)
- You hear the original singer while trying to sing along
- Defeats the purpose

**With Demucs**: ✅
- Pure instrumental backing track (no vocals!)
- Real karaoke experience
- More accurate transcription
- Better word timing alignment

## Quick Installation (Your System - Arch/CachyOS)

```bash
# 1. Install system dependencies
sudo pacman -S lame base-devel

# 2. Activate your virtual environment
cd karaoke-maker
source venv/bin/activate

# 3. Install lameenc
pip install lameenc

# 4. Install Demucs
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs

# 5. Verify installation
python -c "import demucs; print('Demucs installed successfully!')"
```

**That's it!** Now re-run the app and it will automatically use vocal separation.

## Installation Instructions (Other Systems)

### Linux (Ubuntu/Debian)

```bash
# 1. Install system dependencies
sudo apt update
sudo apt install lame liblame-dev build-essential

# 2. Activate your virtual environment
cd karaoke-maker
source venv/bin/activate

# 3. Install lameenc (Python wrapper for LAME)
pip install lameenc

# 4. Install Demucs from GitHub
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs

# 5. Verify installation
python -c "import demucs; print('Demucs installed successfully!')"
```

### Linux (Fedora/RHEL)

```bash
# 1. Install system dependencies
sudo dnf install lame lame-devel gcc gcc-c++ make

# 2. Activate your virtual environment
cd karaoke-maker
source venv/bin/activate

# 3. Install lameenc
pip install lameenc

# 4. Install Demucs
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs

# 5. Verify installation
python -c "import demucs; print('Demucs installed successfully!')"
```

### Linux (Arch)

```bash
# 1. Install system dependencies
sudo pacman -S lame base-devel

# 2. Activate your virtual environment
cd karaoke-maker
source venv/bin/activate

# 3. Install lameenc
pip install lameenc

# 4. Install Demucs
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs
```

### macOS

```bash
# 1. Install Homebrew (if not already installed)
# /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 2. Install LAME
brew install lame

# 3. Activate your virtual environment
cd karaoke-maker
source venv/bin/activate

# 4. Install lameenc
pip install lameenc

# 5. Install Demucs
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs

# 6. Verify installation
python -c "import demucs; print('Demucs installed successfully!')"
```

### Windows

**Note**: Windows installation is more complex due to compilation requirements.

**Option 1: Use Windows Subsystem for Linux (WSL)** - Recommended
```bash
# Install WSL2 with Ubuntu, then follow Ubuntu instructions above
```

**Option 2: Native Windows (Advanced)**
```batch
REM 1. Install Visual Studio Build Tools
REM    Download from: https://visualstudio.microsoft.com/downloads/
REM    Install "Desktop development with C++" workload

REM 2. Install LAME
REM    Download from: https://lame.sourceforge.io/
REM    Add to PATH

REM 3. Activate virtual environment
cd karaoke-maker
venv\Scripts\activate.bat

REM 4. Try installing Demucs directly (may skip lameenc requirement)
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs
```

**Option 3: Skip Demucs on Windows**
The app works fine without Demucs. Consider using it on Linux/macOS or in WSL if you need vocal separation.

## Troubleshooting

### "lameenc failed to build"

**Linux**: Make sure you have `lame` development headers:
```bash
# Ubuntu/Debian
sudo apt install lame liblame-dev build-essential

# Fedora
sudo dnf install lame lame-devel gcc gcc-c++

# Arch
sudo pacman -S lame base-devel
```

**macOS**: Make sure Homebrew LAME is installed:
```bash
brew install lame
```

### "ImportError: cannot import name 'get_model'"

Demucs installation may be incomplete. Try reinstalling:
```bash
pip uninstall demucs
pip install -U git+https://github.com/facebookresearch/demucs#egg=demucs
```

### "CUDA out of memory"

Demucs uses GPU if available. If you run out of CUDA memory:
1. Close other GPU applications
2. Use CPU-only mode by setting: `CUDA_VISIBLE_DEVICES=-1` before running
3. Process shorter songs

### Still having issues?

You can use Karaoke Maker without Demucs:
- The app will automatically detect if Demucs is not installed
- It will use the original audio for transcription
- Quality is still good, just not as refined as with vocal separation

## Verifying Demucs is Working

Run the app and check the console output:
- **With Demucs**: You'll see "Separating vocals (this may take a few minutes)..."
- **Without Demucs**: You'll see "Converting audio (vocal separation not available)..."

## Performance Notes

With Demucs installed:
- **CPU-only**: 3-5 minutes for a 4-minute song
- **GPU (CUDA)**: 30 seconds - 1 minute for a 4-minute song

The first run downloads the Demucs model (~300MB), subsequent runs are faster.

## Uninstalling Demucs

If you want to remove Demucs:

```bash
source venv/bin/activate  # or venv\Scripts\activate.bat on Windows
pip uninstall demucs lameenc
```

The app will automatically fall back to the simpler mode.
