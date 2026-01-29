"""Utility functions for metadata extraction and helpers."""

import os
from mutagen import File
from mutagen.id3 import ID3
from mutagen.mp3 import MP3
from typing import Optional, Tuple


def extract_metadata(mp3_path: str) -> Tuple[Optional[str], Optional[str]]:
    """
    Extract artist and title from MP3 metadata.

    Args:
        mp3_path: Path to MP3 file

    Returns:
        Tuple of (artist, title) or (None, None) if not found
    """
    try:
        audio = File(mp3_path, easy=True)
        if audio is None:
            return None, None

        artist = audio.get('artist', [None])[0]
        title = audio.get('title', [None])[0]

        return artist, title
    except Exception as e:
        print(f"Error extracting metadata: {e}")
        return None, None


def ensure_dir(directory: str) -> None:
    """Create directory if it doesn't exist."""
    os.makedirs(directory, exist_ok=True)


def format_time(seconds: float) -> str:
    """Format seconds to MM:SS format."""
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    return f"{mins:02d}:{secs:02d}"


def sanitize_filename(filename: str) -> str:
    """Remove or replace invalid filename characters."""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename
