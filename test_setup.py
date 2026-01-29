#!/usr/bin/env python3
"""Test script to verify Karaoke Maker setup."""

import sys

def test_imports():
    """Test that all required packages can be imported."""
    print("Testing package imports...")

    tests = [
        ("customtkinter", "CustomTkinter GUI library"),
        ("whisper", "Whisper AI transcription"),
        ("azapi", "AZLyrics API"),
        ("mutagen", "Audio metadata"),
        ("ffmpeg", "FFmpeg Python wrapper"),
        ("PIL", "Pillow image library"),
        ("torch", "PyTorch ML framework"),
        ("torchaudio", "PyTorch audio"),
        ("numpy", "NumPy"),
        ("soundfile", "SoundFile audio I/O"),
    ]

    failed = []
    passed = 0

    for module, description in tests:
        try:
            __import__(module)
            print(f"✓ {description:40} OK")
            passed += 1
        except ImportError as e:
            print(f"✗ {description:40} FAILED: {e}")
            failed.append(module)

    print(f"\n{passed}/{len(tests)} required packages available")

    # Test optional packages
    print("\nTesting optional packages...")
    optional = [
        ("demucs", "Demucs vocal separation (optional)"),
    ]

    for module, description in optional:
        try:
            __import__(module)
            print(f"✓ {description:40} INSTALLED")
        except ImportError:
            print(f"⚠ {description:40} NOT INSTALLED (optional)")

    return len(failed) == 0

def test_ffmpeg():
    """Test that FFmpeg is available."""
    print("\nTesting FFmpeg...")
    import subprocess

    try:
        result = subprocess.run(
            ['ffmpeg', '-version'],
            capture_output=True,
            text=True,
            timeout=5
        )
        version_line = result.stdout.split('\n')[0]
        print(f"✓ FFmpeg found: {version_line}")
        return True
    except FileNotFoundError:
        print("✗ FFmpeg not found in PATH!")
        print("  Please install FFmpeg:")
        print("    Ubuntu/Debian: sudo apt install ffmpeg")
        print("    Fedora: sudo dnf install ffmpeg")
        print("    macOS: brew install ffmpeg")
        return False
    except Exception as e:
        print(f"✗ Error testing FFmpeg: {e}")
        return False

def test_gpu():
    """Test GPU availability."""
    print("\nTesting GPU support...")
    try:
        import torch

        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            capability = torch.cuda.get_device_capability(0)
            major, minor = capability

            print(f"✓ CUDA GPU detected: {gpu_name}")
            print(f"  CUDA version: {torch.version.cuda}")
            print(f"  GPU compute capability: {major}.{minor}")

            # Check compatibility
            if major < 7:
                print(f"  ⚠ WARNING: GPU capability {major}.{minor} is incompatible with PyTorch 2.0+")
                print(f"  PyTorch requires capability >= 7.0")
                print(f"  The app will automatically use CPU mode instead")
                print(f"  This is fine - the app will work, just slower")
                return True
            else:
                print(f"  ✓ GPU is compatible and will be used for acceleration!")
                return True
        else:
            print("⚠ No CUDA GPU detected - will use CPU")
            print("  This is OK, the app will still work!")
            return True
    except Exception as e:
        print(f"⚠ Error checking GPU: {e}")
        return True

def test_app_modules():
    """Test that custom app modules can be imported."""
    print("\nTesting application modules...")

    modules = [
        "utils",
        "audio_processor",
        "lyrics_handler",
        "alignment",
        "video_renderer",
    ]

    failed = []

    for module in modules:
        try:
            __import__(module)
            print(f"✓ {module:30} OK")
        except Exception as e:
            print(f"✗ {module:30} FAILED: {e}")
            failed.append(module)

    return len(failed) == 0

def main():
    """Run all tests."""
    print("=" * 60)
    print("Karaoke Maker - Setup Verification")
    print("=" * 60)

    results = []

    # Test package imports
    results.append(("Package imports", test_imports()))

    # Test FFmpeg
    results.append(("FFmpeg", test_ffmpeg()))

    # Test GPU
    results.append(("GPU support", test_gpu()))

    # Test app modules
    results.append(("App modules", test_app_modules()))

    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)

    all_passed = True
    for name, passed in results:
        status = "✓ PASS" if passed else "✗ FAIL"
        print(f"{name:30} {status}")
        if not passed:
            all_passed = False

    print("=" * 60)

    if all_passed:
        print("\n✓ All tests passed! Ready to run: ./run.sh")
        print("\nOptional: Install Demucs for better quality (see INSTALL_DEMUCS.md)")
        return 0
    else:
        print("\n✗ Some tests failed. Please check errors above.")
        print("\nMost common fixes:")
        print("  1. Run: ./setup.sh (to install dependencies)")
        print("  2. Install FFmpeg (see README.md)")
        print("  3. Activate virtualenv: source venv/bin/activate")
        return 1

if __name__ == "__main__":
    sys.exit(main())
