# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- Windows .exe packaging
- Linux Flatpak packaging
- macOS .app bundle
- Custom font selection
- Adjustable text size and colors
- Video preview before export
- Batch processing support
- LRC file import/export

## [0.1.0] - 2026-01-29

### Added
- Initial release
- Modern GUI using CustomTkinter
- Three lyrics acquisition methods:
  - Auto-transcribe using Whisper AI
  - Online lookup via AZLyrics
  - Manual text entry
- High-quality vocal separation using Demucs
- Word-level timestamp alignment
- Animated karaoke video generation
- Multiple gradient background presets
- Custom background image support
- Cross-platform support (Linux, macOS, Windows source)
- MIT License
- Comprehensive documentation

### Technical Details
- Python 3.8+ support
- GPU acceleration (CUDA) optional
- FFmpeg-based video encoding
- Full HD (1920x1080) video output
- Automatic model downloading and caching

### Known Issues
- Large initial download size due to AI models (~500MB-1GB)
- Processing can be slow on CPU-only systems
- AZLyrics lookup may not find all songs
- Alignment accuracy varies with audio quality

[Unreleased]: https://github.com/usr-wwelsh/karaoke-maker/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/usr-wwelsh/karaoke-maker/releases/tag/v0.1.0
