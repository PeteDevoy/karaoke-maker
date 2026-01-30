"""Forced alignment module for syncing lyrics to audio."""

import sys
import io
import torch
from typing import List, Dict, Optional, Callable
from contextlib import redirect_stderr
import re


class ProgressCapture(io.StringIO):
    """Captures stderr/stdout and parses progress bars (tqdm, percentages, etc.)."""

    def __init__(self, callback: Optional[Callable] = None, original_stream=None):
        super().__init__()
        self.callback = callback
        self.original_stream = original_stream
        self.last_line = ""

    def write(self, text):
        """Override write to capture and parse progress."""
        # Also write to original stream
        if self.original_stream:
            self.original_stream.write(text)
            self.original_stream.flush()

        # Capture the text
        if text and text.strip():
            self.last_line = text
            self._parse_progress(text)

        return len(text)

    def _parse_progress(self, text):
        """Parse progress from various formats."""
        if not self.callback:
            return

        # Parse tqdm format: "9%|██████▋ | 11.7/128.7 [00:19<03:11, 1.64s/seconds]"
        tqdm_match = re.search(r'(\d+)%\|', text)
        if tqdm_match:
            percent = int(tqdm_match.group(1))
            # Extract additional info if available
            detail_match = re.search(r'\|\s*([\d.]+)/([\d.]+)', text)
            if detail_match:
                current = float(detail_match.group(1))
                total = float(detail_match.group(2))
                detail_msg = f"Processing: {current:.1f}/{total:.1f} ({percent}%)"
            else:
                detail_msg = f"Processing: {percent}%"

            # Call with detail progress only (don't override main progress)
            self.callback(None, None, detail_msg, percent)
            return

        # Parse simple percentage format: "45%"
        percent_match = re.search(r'(\d+)%', text)
        if percent_match:
            percent = int(percent_match.group(1))
            self.callback(None, None, text.strip(), percent)
            return

    def flush(self):
        """Override flush."""
        if self.original_stream:
            self.original_stream.flush()
        super().flush()


class LyricsAligner:
    """Handles forced alignment of lyrics to audio."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """
        Initialize LyricsAligner.

        Args:
            progress_callback: Optional callback function(message, progress_percent, detail_message, detail_percent)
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

    def _update_progress(self, message: str = None, percent: float = None, detail_message: str = None, detail_percent: float = None):
        """Update progress via callback if provided."""
        if self.progress_callback:
            self.progress_callback(message, percent, detail_message, detail_percent)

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
        # Split into words while preserving apostrophes and contractions
        # This matches words including apostrophes (ain't, don't, it's, etc.)
        words = re.findall(r"\b[\w']+\b", lyrics_text.lower())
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

        self._update_progress("Transcribing for alignment...", 20, "Running Whisper AI model...", 0)

        # First, transcribe the audio to get word-level timestamps
        try:
            # Capture stderr to get any progress output
            progress_capture = ProgressCapture(
                callback=self._update_progress,
                original_stream=sys.stderr
            )
            with redirect_stderr(progress_capture):
                result = self.whisper_model.transcribe(
                    vocals_path,
                    word_timestamps=True,
                    verbose=False
                )

            self._update_progress("Aligning lyrics...", 60, "Extracting transcription...", 50)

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

            self._update_progress("Matching lyrics to audio...", 80, f"Matching {len(lyrics_words)} words...", 70)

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

                # Calculate similarity score
                # Clean both words for comparison (remove apostrophes for matching)
                lyric_clean = lyric_word.replace("'", "")
                trans_clean = trans_word.replace("'", "")

                # Exact match (best)
                if lyric_word == trans_word or lyric_clean == trans_clean:
                    best_score = 1000  # Very high score
                    best_match = i
                    break

                # Very close match (differ by 1 char)
                elif abs(len(lyric_clean) - len(trans_clean)) <= 1:
                    # Use Levenshtein-like similarity
                    matches = sum(1 for a, b in zip(lyric_clean, trans_clean) if a == b)
                    score = matches / max(len(lyric_clean), len(trans_clean))
                    if score > 0.7 and score * 100 > best_score:  # 70% similarity threshold
                        best_score = score * 100
                        best_match = i

                # Prefix match (words start the same)
                elif len(lyric_word) >= 3 and len(trans_word) >= 3:
                    if trans_word.startswith(lyric_word[:3]) or lyric_word.startswith(trans_word[:3]):
                        score = len(set(lyric_clean) & set(trans_clean))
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
