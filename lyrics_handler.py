"""Lyrics handling module for transcription, lookup, and manual input."""

import os
from typing import List, Dict, Optional, Callable
import torch


class LyricsHandler:
    """Handles lyrics acquisition through various methods."""

    def __init__(self, progress_callback: Optional[Callable[[str, float], None]] = None):
        """
        Initialize LyricsHandler.

        Args:
            progress_callback: Optional callback function(message, progress_percent)
        """
        self.progress_callback = progress_callback
        self.whisper_model = None
        self.device = self._get_device()

    def _get_device(self):
        """Get the appropriate device (CPU or CUDA), checking GPU compatibility."""
        if not torch.cuda.is_available():
            return 'cpu'

        try:
            # Check GPU compute capability
            capability = torch.cuda.get_device_capability(0)
            major, minor = capability

            # PyTorch 2.0+ requires CUDA capability >= 7.0
            if major < 7:
                print(f"GPU detected (capability {major}.{minor}) but incompatible with PyTorch")
                print("Using CPU mode for transcription")
                return 'cpu'

            return 'cuda'
        except Exception as e:
            print(f"Error checking GPU: {e}")
            return 'cpu'

    def _update_progress(self, message: str, percent: float):
        """Update progress via callback if provided."""
        if self.progress_callback:
            self.progress_callback(message, percent)

    def _load_whisper_model(self, model_size: str = 'base'):
        """Load Whisper model for transcription."""
        if self.whisper_model is None:
            self._update_progress("Loading Whisper model...", 0)
            try:
                import whisper
                self.whisper_model = whisper.load_model(model_size, device=self.device)
                self._update_progress("Whisper model loaded", 10)
            except Exception as e:
                raise RuntimeError(f"Failed to load Whisper model: {e}")

    def transcribe_with_timestamps(
        self,
        vocals_path: str,
        model_size: str = 'base'
    ) -> List[Dict[str, any]]:
        """
        Auto-transcribe vocals with word-level timestamps using Whisper.

        Args:
            vocals_path: Path to vocals audio file
            model_size: Whisper model size (tiny, base, small, medium, large)

        Returns:
            List of dicts with 'word', 'start', 'end' keys
        """
        self._load_whisper_model(model_size)

        self._update_progress("Transcribing vocals...", 15)

        try:
            # Transcribe with word-level timestamps
            result = self.whisper_model.transcribe(
                vocals_path,
                word_timestamps=True,
                verbose=False
            )

            self._update_progress("Processing transcription...", 80)

            # Extract word-level timestamps
            words_with_timestamps = []

            for segment in result.get('segments', []):
                for word_info in segment.get('words', []):
                    words_with_timestamps.append({
                        'word': word_info['word'].strip(),
                        'start': word_info['start'],
                        'end': word_info['end']
                    })

            self._update_progress("Transcription complete", 100)

            return words_with_timestamps

        except Exception as e:
            raise RuntimeError(f"Transcription failed: {e}")

    def lookup_lyrics(self, artist: str, title: str) -> Optional[str]:
        """
        Look up lyrics from AZLyrics using azapi.

        Args:
            artist: Artist name
            title: Song title

        Returns:
            Lyrics text or None if not found
        """
        self._update_progress("Looking up lyrics...", 20)

        try:
            from azapi import AZlyrics

            # Clean up artist and title (remove special chars, extra spaces)
            import re
            artist_clean = re.sub(r'[^\w\s]', '', artist).strip().lower()
            title_clean = re.sub(r'[^\w\s]', '', title).strip().lower()

            self._update_progress(f"Searching for {artist} - {title}...", 40)

            # Try with original names first
            api = AZlyrics('google')
            api.artist = artist
            api.title = title

            lyrics = api.getLyrics(save=False, ext='txt')

            # If not found, try with cleaned names
            if not lyrics:
                self._update_progress("Retrying with cleaned search terms...", 60)
                api.artist = artist_clean
                api.title = title_clean
                lyrics = api.getLyrics(save=False, ext='txt')

            if lyrics:
                self._update_progress("Lyrics found", 100)
                return lyrics
            else:
                self._update_progress("Lyrics not found", 100)
                print(f"No lyrics found for: {artist} - {title}")
                print(f"Try: Auto-transcribe mode or manual entry")
                return None

        except Exception as e:
            error_msg = str(e)
            print(f"Lyrics lookup failed: {error_msg}")
            print(f"AZLyrics may be blocking requests or song not in database")
            print(f"Suggestion: Use Auto-transcribe or Manual entry instead")
            self._update_progress("Lyrics lookup failed", 100)
            return None

    def parse_manual_lyrics(self, text: str) -> str:
        """
        Parse manually entered lyrics.

        Args:
            text: Raw lyrics text from user

        Returns:
            Cleaned lyrics text
        """
        # Basic cleaning - remove extra whitespace, normalize line breaks
        lines = [line.strip() for line in text.split('\n')]
        cleaned = '\n'.join(line for line in lines if line)
        return cleaned

    def cleanup(self):
        """Clean up models from memory."""
        if self.whisper_model is not None:
            del self.whisper_model
            self.whisper_model = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
