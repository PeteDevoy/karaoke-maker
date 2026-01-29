"""Forced alignment module for syncing lyrics to audio."""

import torch
from typing import List, Dict, Optional, Callable
import re


class LyricsAligner:
    """Handles forced alignment of lyrics to audio."""

    def __init__(self, progress_callback: Optional[Callable[[str, float], None]] = None):
        """
        Initialize LyricsAligner.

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
                print("Using CPU mode for alignment")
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
        """Load Whisper model."""
        if self.whisper_model is None:
            self._update_progress("Loading alignment model...", 0)
            try:
                import whisper
                self.whisper_model = whisper.load_model(model_size, device=self.device)
                self._update_progress("Alignment model loaded", 10)
            except Exception as e:
                raise RuntimeError(f"Failed to load alignment model: {e}")

    def _prepare_lyrics_text(self, lyrics_text: str) -> List[str]:
        """
        Prepare lyrics text for alignment.

        Args:
            lyrics_text: Raw lyrics text

        Returns:
            List of words
        """
        # Remove extra whitespace and split into words
        words = re.findall(r'\b\w+\b', lyrics_text.lower())
        return words

    def align_lyrics_to_audio(
        self,
        lyrics_text: str,
        vocals_path: str,
        model_size: str = 'base'
    ) -> List[Dict[str, any]]:
        """
        Align lyrics text to vocal audio using Whisper.

        Args:
            lyrics_text: Plain text lyrics
            vocals_path: Path to vocals audio file
            model_size: Whisper model size

        Returns:
            List of dicts with 'word', 'start', 'end' keys
        """
        self._load_whisper_model(model_size)

        self._update_progress("Transcribing for alignment...", 20)

        # First, transcribe the audio to get word-level timestamps
        try:
            result = self.whisper_model.transcribe(
                vocals_path,
                word_timestamps=True,
                verbose=False
            )

            self._update_progress("Aligning lyrics...", 60)

            # Extract transcribed words with timestamps
            transcribed_words = []
            for segment in result.get('segments', []):
                for word_info in segment.get('words', []):
                    transcribed_words.append({
                        'word': word_info['word'].strip().lower(),
                        'start': word_info['start'],
                        'end': word_info['end']
                    })

            # Prepare provided lyrics
            lyrics_words = self._prepare_lyrics_text(lyrics_text)

            self._update_progress("Matching lyrics to audio...", 80)

            # Try to match provided lyrics to transcribed words
            aligned_lyrics = self._match_lyrics(lyrics_words, transcribed_words)

            self._update_progress("Alignment complete", 100)

            return aligned_lyrics

        except Exception as e:
            raise RuntimeError(f"Alignment failed: {e}")

    def _match_lyrics(
        self,
        lyrics_words: List[str],
        transcribed_words: List[Dict[str, any]]
    ) -> List[Dict[str, any]]:
        """
        Match provided lyrics to transcribed words.

        This is a simple matching algorithm. For better results, consider
        using dynamic time warping or more sophisticated alignment.

        Args:
            lyrics_words: List of words from provided lyrics
            transcribed_words: List of word dicts from Whisper transcription

        Returns:
            List of aligned word dicts
        """
        aligned = []

        # Simple sequential matching
        # This assumes the lyrics and transcription are roughly in order
        trans_idx = 0

        for lyric_word in lyrics_words:
            # Try to find matching word in transcription
            best_match = None
            best_score = 0

            # Look ahead in transcription for best match
            for i in range(trans_idx, min(trans_idx + 10, len(transcribed_words))):
                trans_word = transcribed_words[i]['word']

                # Simple similarity: check if words start with same letters
                if trans_word.startswith(lyric_word[:3]) or lyric_word.startswith(trans_word[:3]):
                    score = len(set(lyric_word) & set(trans_word))
                    if score > best_score:
                        best_score = score
                        best_match = i

            if best_match is not None:
                aligned.append({
                    'word': lyric_word,
                    'start': transcribed_words[best_match]['start'],
                    'end': transcribed_words[best_match]['end']
                })
                trans_idx = best_match + 1
            elif trans_idx < len(transcribed_words):
                # No good match found, use next available timestamp
                aligned.append({
                    'word': lyric_word,
                    'start': transcribed_words[trans_idx]['start'],
                    'end': transcribed_words[trans_idx]['end']
                })
                trans_idx += 1
            else:
                # Ran out of transcribed words, estimate timing
                if aligned:
                    # Use timing from previous word
                    prev = aligned[-1]
                    duration = prev['end'] - prev['start']
                    aligned.append({
                        'word': lyric_word,
                        'start': prev['end'],
                        'end': prev['end'] + duration
                    })
                else:
                    # No reference, use arbitrary timing
                    aligned.append({
                        'word': lyric_word,
                        'start': 0.0,
                        'end': 0.5
                    })

        return aligned

    def cleanup(self):
        """Clean up models from memory."""
        if self.whisper_model is not None:
            del self.whisper_model
            self.whisper_model = None
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
