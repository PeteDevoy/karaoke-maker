"""Video rendering module for generating karaoke videos."""

import os
from typing import List, Dict, Optional, Callable, Tuple
from PIL import Image, ImageDraw, ImageFont
import subprocess
import tempfile
import shutil
import numpy as np
import io


class VideoRenderer:
    """Handles karaoke video generation."""

    def __init__(self, progress_callback: Optional[Callable] = None):
        """
        Initialize VideoRenderer.

        Args:
            progress_callback: Optional callback function(message, progress_percent, detail_message, detail_percent)
        """
        self.progress_callback = progress_callback
        self.fps = 15  # 15 FPS is plenty for lyrics (text doesn't need high FPS)
        self.resolution = (1920, 1080)  # Full HD
        self._font_cache = {}  # Cache loaded fonts to avoid reloading
        self._frame_cache = {}  # Cache rendered frames to avoid re-rendering identical frames
        self._cache_hits = 0  # Track how many times cache was used
        self._cache_misses = 0  # Track how many times we had to render

    def _update_progress(self, message: str = None, percent: float = None, detail_message: str = None, detail_percent: float = None):
        """Update progress via callback if provided."""
        if self.progress_callback:
            self.progress_callback(message, percent, detail_message, detail_percent)

    def _create_gradient_background(
        self,
        width: int,
        height: int,
        colors: Tuple[Tuple[int, int, int], Tuple[int, int, int]]
    ) -> Image.Image:
        """
        Create a gradient background.

        Args:
            width: Image width
            height: Image height
            colors: Tuple of (top_color, bottom_color) as RGB tuples

        Returns:
            PIL Image with gradient
        """
        image = Image.new('RGB', (width, height))
        draw = ImageDraw.Draw(image)

        top_color, bottom_color = colors

        for y in range(height):
            # Linear interpolation between colors
            ratio = y / height
            r = int(top_color[0] * (1 - ratio) + bottom_color[0] * ratio)
            g = int(top_color[1] * (1 - ratio) + bottom_color[1] * ratio)
            b = int(top_color[2] * (1 - ratio) + bottom_color[2] * ratio)

            draw.line([(0, y), (width, y)], fill=(r, g, b))

        return image

    def _get_font(self, size: int) -> ImageFont.FreeTypeFont:
        """Get font for text rendering (cached)."""
        # Check cache first
        if size in self._font_cache:
            return self._font_cache[size]

        # Try common font paths (in order of preference)
        font_paths = [
            # Linux - Arch/Manjaro style (TTF directory)
            '/usr/share/fonts/TTF/DejaVuSans-Bold.ttf',
            '/usr/share/fonts/TTF/DejaVuSans.ttf',
            # Linux - Debian/Ubuntu style
            '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
            '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
            '/usr/share/fonts/truetype/liberation/LiberationSans.ttf',
            # Linux - Other common locations
            '/usr/share/fonts/liberation/LiberationSans-Bold.ttf',
            '/usr/share/fonts/noto/NotoSans-Bold.ttf',
            # Windows
            'C:\\Windows\\Fonts\\arialbd.ttf',
            'C:\\Windows\\Fonts\\arial.ttf',
            # macOS
            '/System/Library/Fonts/Helvetica.ttc',
            '/Library/Fonts/Arial.ttf',
        ]

        for font_path in font_paths:
            if os.path.exists(font_path):
                try:
                    font = ImageFont.truetype(font_path, size)
                    # Only print once when font is first loaded
                    print(f"Loaded font: {font_path} at size {size}")
                    self._font_cache[size] = font
                    return font
                except Exception as e:
                    # Only print errors on first attempt
                    if not self._font_cache:
                        print(f"Failed to load {font_path}: {e}")
                    continue

        # Last resort: try to find ANY TrueType font
        import glob
        for pattern in ['/usr/share/fonts/**/*.ttf', '/usr/share/fonts/**/*.TTF']:
            fonts = glob.glob(pattern, recursive=True)
            if fonts:
                try:
                    font = ImageFont.truetype(fonts[0], size)
                    print(f"Loaded fallback font: {fonts[0]} at size {size}")
                    self._font_cache[size] = font
                    return font
                except Exception:
                    pass

        # ERROR: No scalable fonts found!
        raise RuntimeError(
            "No TrueType fonts found on system! "
            "Please install fonts: sudo apt install fonts-dejavu-core"
        )

    def _get_frame_cache_key(
        self,
        current_words: List[Dict[str, any]],
        current_time: float
    ) -> str:
        """
        Generate cache key for smooth scrolling frames.
        Uses frame number for time-based caching.
        """
        # For smooth scrolling, use frame number at 15 fps
        # This allows some frame reuse while enabling smooth animation
        frame_num = int(current_time * 15)

        # Find current word for cache key
        current_word_idx = -1
        for i, word_info in enumerate(current_words):
            if word_info['start'] <= current_time <= word_info['end']:
                current_word_idx = i
                break

        return f"scroll_{frame_num}_{current_word_idx}"

    def _render_lyrics_frame(
        self,
        background: Image.Image,
        current_words: List[Dict[str, any]],
        current_time: float
    ) -> Image.Image:
        """
        Render a single frame with lyrics (with caching).

        Args:
            background: Background image
            current_words: List of word dicts to display
            current_time: Current timestamp in seconds

        Returns:
            Rendered frame as PIL Image
        """
        # Check cache first
        cache_key = self._get_frame_cache_key(current_words, current_time)
        if cache_key in self._frame_cache:
            self._cache_hits += 1
            return self._frame_cache[cache_key]

        self._cache_misses += 1

        frame = background.copy()
        draw = ImageDraw.Draw(frame)

        width, height = frame.size

        # Large font for readability
        font_size = 100
        font = self._get_font(font_size)

        if not current_words:
            return frame

        # Group ALL words into lines (max width 70% of screen)
        max_line_width = int(width * 0.7)
        lines = self._group_words_into_lines(current_words, font, draw, max_line_width)

        # Calculate line height and spacing
        line_height = int(font_size * 1.5)  # Comfortable line spacing

        # Find which line contains the current word
        current_line_idx = 0
        for line_idx, line_words in enumerate(lines):
            for word_info in line_words:
                if word_info['start'] <= current_time <= word_info['end']:
                    current_line_idx = line_idx
                    break

        # Calculate scroll offset to keep current line in lower third of screen
        target_y = int(height * 0.65)  # Position current line at 65% down (lower third)
        scroll_offset = target_y - (current_line_idx * line_height)

        # Render each line with scroll offset (Star Wars style scrolling)
        for i, line_words in enumerate(lines):
            y_position = scroll_offset + (i * line_height)

            # Skip lines that are off-screen (optimization)
            if y_position < -line_height or y_position > height + line_height:
                continue

            # Calculate total width of this line
            line_width = 0
            for word_info in line_words:
                word = word_info['word']
                try:
                    bbox = draw.textbbox((0, 0), word + ' ', font=font)
                    word_width = bbox[2] - bbox[0]
                except Exception:
                    word_width = len(word) * 70
                line_width += word_width

            # Start x position (centered horizontally)
            x_position = (width - line_width) // 2

            # Draw each word in the line
            for word_info in line_words:
                # Normalize apostrophes to standard ASCII (fixes rendering issues)
                word = word_info['word'].replace(''', "'").replace(''', "'").replace('`', "'")
                start = word_info['start']
                end = word_info['end']

                # Determine color based on timing
                if start <= current_time <= end:
                    color = (255, 255, 0)  # Bright yellow for current word
                elif current_time < start:
                    color = (220, 220, 220)  # Light gray for upcoming words (readable but not distracting)
                else:
                    color = (160, 160, 160)  # Medium gray for past words (still readable for context)

                # Draw word with simple shadow (much faster than full outline)
                # Single shadow offset instead of 9x rendering
                draw.text(
                    (x_position + 3, y_position + 3),
                    word + ' ',
                    fill=(0, 0, 0),  # Black shadow
                    font=font
                )

                # Draw main text
                draw.text(
                    (x_position, y_position),
                    word + ' ',
                    fill=color,
                    font=font,
                    stroke_width=2,  # Built-in outline (much faster!)
                    stroke_fill=(0, 0, 0)
                )

                # Move x position for next word
                try:
                    bbox = draw.textbbox((0, 0), word + ' ', font=font)
                    word_width = bbox[2] - bbox[0]
                except Exception:
                    word_width = len(word) * 70
                x_position += word_width

        # Cache the rendered frame
        self._frame_cache[cache_key] = frame

        return frame

    def _render_lyrics_frame_fast(
        self,
        background: Image.Image,
        current_words: List[Dict[str, any]],
        current_time: float,
        prerendered_words: Dict[str, Image.Image]
    ) -> Image.Image:
        """
        Render frame using pre-rendered words (MUCH faster than drawing text).
        Just composites pre-rendered word images onto background.

        Args:
            background: Background image
            current_words: List of word dicts to display
            current_time: Current timestamp in seconds
            prerendered_words: Dict of pre-rendered word images

        Returns:
            Rendered frame as PIL Image
        """
        frame = background.copy()

        width, height = frame.size

        if not current_words:
            return frame

        # Group ALL words into lines (for smooth scrolling)
        # Create temporary draw just for text measurement
        temp_draw = ImageDraw.Draw(frame)
        font = self._get_font(100)
        max_line_width = int(width * 0.7)
        lines = self._group_words_into_lines(current_words, font, temp_draw, max_line_width)

        # Calculate line height and spacing
        line_height = int(100 * 1.5)

        # Find which line contains the current word (or last sung word if in gap)
        current_line_idx = 0
        for line_idx, line_words in enumerate(lines):
            for word_info in line_words:
                if word_info['start'] <= current_time <= word_info['end']:
                    current_line_idx = line_idx
                    break
                elif word_info['end'] < current_time:
                    # This word was already sung, keep tracking it
                    current_line_idx = line_idx

        # Calculate scroll offset to keep current line in lower third
        target_y = int(height * 0.65)
        scroll_offset = target_y - (current_line_idx * line_height)

        # Composite pre-rendered words onto frame
        for i, line_words in enumerate(lines):
            y_position = scroll_offset + (i * line_height)

            # Skip lines that are off-screen
            if y_position < -line_height or y_position > height + line_height:
                continue

            # Calculate total width of this line to center it
            line_width = sum(
                prerendered_words.get(f"{w['idx']}_future",
                                     Image.new('RGBA', (70, 100))).width
                for w in line_words
            )

            # Start x position (centered horizontally)
            x_position = (width - line_width) // 2

            # Composite each word in the line
            for word_info in line_words:
                # Get word index from word_info
                word_idx = word_info['idx']

                # Determine color state
                if word_info['start'] <= current_time <= word_info['end']:
                    state = 'current'
                elif current_time < word_info['start']:
                    state = 'future'
                else:
                    state = 'past'

                # Get pre-rendered word image
                word_key = f"{word_idx}_{state}"
                if word_key in prerendered_words:
                    word_img = prerendered_words[word_key]

                    # Composite word onto frame using alpha channel
                    frame.paste(word_img, (x_position, y_position), word_img)

                    x_position += word_img.width

        return frame

    def _render_countdown_frame(
        self,
        background: Image.Image,
        time_until_next: float,
        next_line_preview: str
    ) -> Image.Image:
        """
        Render countdown display during gaps between verses.

        Args:
            background: Background image
            time_until_next: Seconds until next word starts
            next_line_preview: Preview text of upcoming line

        Returns:
            Rendered frame with countdown display
        """
        frame = background.copy()
        draw = ImageDraw.Draw(frame)
        width, height = frame.size

        # Countdown number (large and centered)
        countdown_num = int(time_until_next) + 1
        countdown_font_size = 200
        countdown_font = self._get_font(countdown_font_size)
        countdown_text = str(countdown_num)

        # Get countdown text dimensions
        try:
            bbox = draw.textbbox((0, 0), countdown_text, font=countdown_font)
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
        except Exception:
            text_width = countdown_font_size * 0.6
            text_height = countdown_font_size

        # Draw "Next verse in:" label
        label_font_size = 60
        label_font = self._get_font(label_font_size)
        label_text = "Next verse in:"
        label_y = int(height * 0.35)

        try:
            label_bbox = draw.textbbox((0, 0), label_text, font=label_font)
            label_width = label_bbox[2] - label_bbox[0]
        except Exception:
            label_width = len(label_text) * label_font_size * 0.5

        label_x = (width - label_width) // 2

        # Draw label with shadow
        draw.text((label_x + 2, label_y + 2), label_text, fill=(0, 0, 0), font=label_font)
        draw.text((label_x, label_y), label_text, fill=(200, 200, 200), font=label_font)

        # Draw countdown number
        countdown_x = (width - text_width) // 2
        countdown_y = int(height * 0.42)

        # Shadow
        draw.text(
            (countdown_x + 4, countdown_y + 4),
            countdown_text,
            fill=(0, 0, 0),
            font=countdown_font
        )

        # Main countdown number (bright yellow)
        draw.text(
            (countdown_x, countdown_y),
            countdown_text,
            fill=(255, 255, 0),
            font=countdown_font,
            stroke_width=3,
            stroke_fill=(0, 0, 0)
        )

        # Progress bar
        bar_width = int(width * 0.5)
        bar_height = 20
        bar_x = (width - bar_width) // 2
        bar_y = countdown_y + text_height + 40

        # Background bar (dark)
        draw.rectangle(
            [(bar_x, bar_y), (bar_x + bar_width, bar_y + bar_height)],
            fill=(50, 50, 50),
            outline=(100, 100, 100),
            width=2
        )

        # Progress fill (yellow, decreasing as time runs out)
        progress = 1.0 - (time_until_next % 1.0)  # Progress within current second
        fill_width = int(bar_width * progress)
        if fill_width > 0:
            draw.rectangle(
                [(bar_x, bar_y), (bar_x + fill_width, bar_y + bar_height)],
                fill=(255, 255, 0)
            )

        # Next line preview
        if next_line_preview:
            preview_font_size = 50
            preview_font = self._get_font(preview_font_size)
            preview_y = bar_y + bar_height + 60

            # "Next:" label
            next_label = "Next:"
            try:
                next_bbox = draw.textbbox((0, 0), next_label, font=preview_font)
                next_width = next_bbox[2] - next_bbox[0]
            except Exception:
                next_width = len(next_label) * preview_font_size * 0.5

            next_x = (width - next_width) // 2
            draw.text((next_x + 2, preview_y + 2), next_label, fill=(0, 0, 0), font=preview_font)
            draw.text((next_x, preview_y), next_label, fill=(150, 150, 150), font=preview_font)

            # Preview text
            preview_text_y = preview_y + preview_font_size + 10
            try:
                preview_bbox = draw.textbbox((0, 0), next_line_preview, font=preview_font)
                preview_width = preview_bbox[2] - preview_bbox[0]
            except Exception:
                preview_width = len(next_line_preview) * preview_font_size * 0.5

            preview_x = (width - preview_width) // 2
            draw.text(
                (preview_x + 2, preview_text_y + 2),
                next_line_preview,
                fill=(0, 0, 0),
                font=preview_font
            )
            draw.text(
                (preview_x, preview_text_y),
                next_line_preview,
                fill=(220, 220, 220),
                font=preview_font,
                stroke_width=1,
                stroke_fill=(0, 0, 0)
            )

        return frame

    def _group_words_into_lines(
        self,
        words: List[Dict[str, any]],
        font,
        draw,
        max_width: int
    ) -> List[List[Dict[str, any]]]:
        """
        Group words into lines that fit within max_width.

        Args:
            words: List of word dicts
            font: Font to use for measuring
            draw: ImageDraw object for text measurement
            max_width: Maximum width per line in pixels

        Returns:
            List of lines, where each line is a list of word dicts
        """
        lines = []
        current_line = []
        current_width = 0

        for word_info in words:
            # Normalize apostrophes to standard ASCII
            word = word_info['word'].replace(''', "'").replace(''', "'").replace('`', "'")

            # Measure word width
            try:
                bbox = draw.textbbox((0, 0), word + ' ', font=font)
                word_width = bbox[2] - bbox[0]
            except Exception:
                word_width = len(word) * 70

            # Check if word fits in current line
            if current_width + word_width <= max_width:
                current_line.append(word_info)
                current_width += word_width
            else:
                # Start new line
                if current_line:
                    lines.append(current_line)
                current_line = [word_info]
                current_width = word_width

        # Add last line
        if current_line:
            lines.append(current_line)

        return lines

    def _get_stable_phrase_window(
        self,
        aligned_lyrics: List[Dict[str, any]],
        current_time: float
    ) -> List[Dict[str, any]]:
        """
        Return ALL lyrics for smooth scrolling display (Star Wars style).
        No windowing - all lyrics are returned and scroll smoothly.

        Args:
            aligned_lyrics: Full list of word timestamps
            current_time: Current time in seconds

        Returns:
            All lyrics (entire song)
        """
        return aligned_lyrics

    def _is_in_gap(self, aligned_lyrics: List[Dict[str, any]], current_time: float) -> bool:
        """
        Check if current time is in a large gap between verses.
        Detects gaps based on time between consecutive words (handles Whisper hallucinations).

        Args:
            aligned_lyrics: Full list of word timestamps
            current_time: Current time in seconds

        Returns:
            True if in a large gap (>6s between words), False otherwise
        """
        # Find the last word that ended before current_time
        last_word = None
        for word_info in aligned_lyrics:
            if word_info['end'] < current_time:
                last_word = word_info
            else:
                break

        # Find the next word that starts after current_time
        next_word = None
        for word_info in aligned_lyrics:
            if word_info['start'] > current_time:
                next_word = word_info
                break

        # Check if there's a large gap between last and next word
        if last_word and next_word:
            gap_size = next_word['start'] - last_word['end']
            return gap_size > 6.0

        return False

    def _get_next_word_time(self, aligned_lyrics: List[Dict[str, any]], current_time: float) -> float:
        """
        Get the start time of the next word after current time.

        Args:
            aligned_lyrics: Full list of word timestamps
            current_time: Current time in seconds

        Returns:
            Start time of next word, or current_time if no next word
        """
        for word_info in aligned_lyrics:
            if word_info['start'] > current_time:
                return word_info['start']
        return current_time

    def _get_next_line_preview(
        self,
        aligned_lyrics: List[Dict[str, any]],
        current_time: float,
        max_words: int = 8
    ) -> str:
        """
        Get preview text of the next line (for countdown display).

        Args:
            aligned_lyrics: Full list of word timestamps
            current_time: Current time in seconds
            max_words: Maximum words to include in preview

        Returns:
            Preview text of next line
        """
        next_words = []
        for word_info in aligned_lyrics:
            if word_info['start'] > current_time:
                next_words.append(word_info['word'])
                if len(next_words) >= max_words:
                    break

        if not next_words:
            return ""

        preview = ' '.join(next_words)
        if len(next_words) >= max_words:
            preview += "..."
        return preview

    def generate_karaoke_video(
        self,
        original_audio_path: str,
        aligned_lyrics: List[Dict[str, any]],
        output_path: str,
        background_image: Optional[str] = None,
        gradient_colors: Optional[Tuple[Tuple[int, int, int], Tuple[int, int, int]]] = None
    ) -> None:
        """
        Generate karaoke video with animated lyrics.

        Args:
            original_audio_path: Path to original audio file
            aligned_lyrics: List of word dicts with timestamps
            output_path: Path for output video file
            background_image: Optional path to custom background image
            gradient_colors: Optional gradient colors (top, bottom) as RGB tuples
        """
        self._update_progress("Preparing video rendering...", 0)

        # Load or create background
        if background_image and os.path.exists(background_image):
            self._update_progress("Loading background image...", 5)
            background = Image.open(background_image)
            background = background.resize(self.resolution)
        else:
            self._update_progress("Creating gradient background...", 5)
            if gradient_colors is None:
                # Default blue-purple gradient
                gradient_colors = ((30, 60, 114), (142, 45, 226))
            background = self._create_gradient_background(
                self.resolution[0],
                self.resolution[1],
                gradient_colors
            )

        # Ensure background is in RGB mode (faster rendering)
        if background.mode != 'RGB':
            background = background.convert('RGB')

        # Get actual audio duration
        import subprocess
        try:
            result = subprocess.run(
                ['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                 '-of', 'default=noprint_wrappers=1:nokey=1', audio_path],
                capture_output=True,
                text=True,
                timeout=5
            )
            audio_duration = float(result.stdout.strip())
        except Exception:
            audio_duration = None

        # Calculate video duration from lyrics, but cap at audio duration
        if aligned_lyrics:
            lyrics_duration = aligned_lyrics[-1]['end'] + 2.0  # Add 2 seconds padding
            if audio_duration:
                duration = min(lyrics_duration, audio_duration)
                if lyrics_duration > audio_duration + 5:
                    print(f"Warning: Lyrics extend {lyrics_duration - audio_duration:.1f}s past audio end")
                    print(f"Capping video to audio duration: {audio_duration:.1f}s")
            else:
                duration = lyrics_duration
        else:
            duration = audio_duration if audio_duration else 10.0

        total_frames = int(duration * self.fps)

        self._update_progress("Rendering and encoding video...", 10)

        # Add index to each word for fast lookup during rendering
        for idx, word_info in enumerate(aligned_lyrics):
            word_info['idx'] = idx

        # Pre-render all words for fast compositing (HUGE performance boost)
        self._update_progress("Pre-rendering lyrics...", 5)
        prerendered_words = self._prerender_all_words(aligned_lyrics)

        # Pipe frames directly to FFmpeg (MUCH faster than saving to disk)
        self._encode_video_piped(
            background,
            aligned_lyrics,
            original_audio_path,
            output_path,
            total_frames,
            prerendered_words
        )

        self._update_progress("Video generation complete", 100)

    def _prerender_all_words(
        self,
        aligned_lyrics: List[Dict[str, any]]
    ) -> Dict[str, Image.Image]:
        """
        Pre-render all words in all color states for fast compositing.
        Renders each word once, then reuses during video generation.

        Args:
            aligned_lyrics: List of word dicts with timestamps

        Returns:
            Dict mapping "word_idx_state" to pre-rendered PIL Image (RGBA)
        """
        if not aligned_lyrics:
            return {}

        font_size = 100
        font = self._get_font(font_size)

        prerendered = {}

        # Color states
        colors = {
            'past': (160, 160, 160),      # Medium gray for past words
            'current': (255, 255, 0),      # Bright yellow for current word
            'future': (220, 220, 220)      # Light gray for upcoming words
        }

        for idx, word_info in enumerate(aligned_lyrics):
            # Normalize apostrophes to standard ASCII
            word = word_info['word'].replace(''', "'").replace(''', "'").replace('`', "'")

            # Render word in each state
            for state, color in colors.items():
                word_img = self._render_word_image(word, font, color)
                prerendered[f"{idx}_{state}"] = word_img

        return prerendered

    def _render_word_image(
        self,
        word: str,
        font,
        color: Tuple[int, int, int]
    ) -> Image.Image:
        """
        Render a single word as a transparent RGBA image with shadow and outline.

        Args:
            word: The word to render
            font: Font to use
            color: RGB color tuple

        Returns:
            PIL Image in RGBA mode with transparent background
        """
        # Create temporary draw to measure text
        temp_img = Image.new('RGBA', (1, 1))
        temp_draw = ImageDraw.Draw(temp_img)

        # Measure word size (include space after word)
        word_with_space = word + ' '
        stroke_width = 2

        try:
            bbox = temp_draw.textbbox((0, 0), word_with_space, font=font, stroke_width=stroke_width)
            # bbox is (left, top, right, bottom) and can have negative offsets
            text_width = bbox[2] - bbox[0]
            text_height = bbox[3] - bbox[1]
            # Account for negative offsets (ascenders/descenders)
            offset_x = -bbox[0] if bbox[0] < 0 else 0
            offset_y = -bbox[1] if bbox[1] < 0 else 0
        except Exception:
            text_width = len(word_with_space) * 70
            text_height = 120
            offset_x = 10
            offset_y = 20

        # Add generous padding for shadow (3px), stroke (2px), and safety margin
        padding = 30  # Large padding to prevent any clipping
        img_width = int(text_width + offset_x + padding * 2 + stroke_width * 2)
        img_height = int(text_height + offset_y + padding * 2 + stroke_width * 2)

        # Create transparent image
        img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)

        # Text position accounting for offsets and stroke
        text_x = padding + offset_x + stroke_width
        text_y = padding + offset_y + stroke_width

        # Draw shadow (offset)
        draw.text(
            (text_x + 3, text_y + 3),
            word_with_space,
            fill=(0, 0, 0, 255),
            font=font
        )

        # Draw main text with outline
        draw.text(
            (text_x, text_y),
            word_with_space,
            fill=color + (255,),  # Add alpha channel
            font=font,
            stroke_width=2,
            stroke_fill=(0, 0, 0, 255)
        )

        return img

    def _encode_video_piped(
        self,
        background: Image.Image,
        aligned_lyrics: List[Dict[str, any]],
        audio_path: str,
        output_path: str,
        total_frames: int,
        prerendered_words: Dict[str, Image.Image]
    ) -> None:
        """
        Encode video by piping frames directly to FFmpeg (MUCH faster than saving to disk).

        Args:
            background: Background image
            aligned_lyrics: List of word dicts with timestamps
            audio_path: Path to audio file
            output_path: Output video path
            total_frames: Total number of frames to render
        """
        # Detect GPU encoding (with compatibility check)
        video_codec = 'libx264'
        codec_preset = 'veryfast'

        try:
            # Check if GPU is compatible (same check as PyTorch modules)
            import torch
            gpu_compatible = False

            if torch.cuda.is_available():
                try:
                    capability = torch.cuda.get_device_capability(0)
                    major, minor = capability
                    # Only use GPU encoding if capability >= 7.0
                    if major >= 7:
                        gpu_compatible = True
                    else:
                        print(f"GPU detected (capability {major}.{minor}) but too old for reliable encoding")
                        print("Using CPU encoding (libx264) instead")
                except Exception:
                    pass

            # Only try GPU encoding if GPU is compatible
            if gpu_compatible:
                result = subprocess.run(
                    ['ffmpeg', '-hide_banner', '-encoders'],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if 'h264_nvenc' in result.stdout:
                    video_codec = 'h264_nvenc'
                    codec_preset = 'p4'
                    print("Using GPU encoding (h264_nvenc) for faster video generation")
        except Exception:
            pass

        # FFmpeg command to read raw RGB frames from stdin
        ffmpeg_cmd = [
            'ffmpeg',
            '-y',  # Overwrite output file
            '-f', 'rawvideo',
            '-vcodec', 'rawvideo',
            '-s', f'{self.resolution[0]}x{self.resolution[1]}',
            '-pix_fmt', 'rgb24',
            '-r', str(self.fps),
            '-i', '-',  # Read from stdin
            '-i', audio_path,
            '-c:v', video_codec,
            '-preset', codec_preset,
            '-crf', '25',
            '-c:a', 'aac',
            '-b:a', '192k',
            '-pix_fmt', 'yuv420p',
            '-shortest',
            '-threads', '0',
            output_path
        ]

        try:
            # Start FFmpeg process
            # Use DEVNULL for stderr to prevent deadlock (FFmpeg writes lots of progress info)
            process = subprocess.Popen(
                ffmpeg_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            # Render and pipe frames
            for frame_num in range(total_frames):
                current_time = frame_num / self.fps

                # Check if we're in a gap between words
                if aligned_lyrics and self._is_in_gap(aligned_lyrics, current_time):
                    next_word_time = self._get_next_word_time(aligned_lyrics, current_time)
                    time_until_next = next_word_time - current_time

                    # Show countdown for gaps > 6 seconds
                    if time_until_next > 6.0:
                        next_line = self._get_next_line_preview(aligned_lyrics, current_time)
                        frame = self._render_countdown_frame(
                            background,
                            time_until_next,
                            next_line
                        )
                    else:
                        # Short gap, show normal scrolling lyrics
                        words_to_display = self._get_stable_phrase_window(
                            aligned_lyrics,
                            current_time
                        )
                        frame = self._render_lyrics_frame_fast(
                            background,
                            words_to_display,
                            current_time,
                            prerendered_words
                        )
                else:
                    # Normal rendering - word is active
                    words_to_display = self._get_stable_phrase_window(
                        aligned_lyrics,
                        current_time
                    )
                    frame = self._render_lyrics_frame_fast(
                        background,
                        words_to_display,
                        current_time,
                        prerendered_words
                    )

                # Convert PIL Image to raw RGB bytes
                frame_bytes = frame.tobytes()

                # Write frame to FFmpeg stdin
                process.stdin.write(frame_bytes)

                # Update progress
                if frame_num % self.fps == 0:  # Update every second
                    progress = 10 + (frame_num / total_frames) * 85
                    detail_percent = (frame_num / total_frames) * 100
                    self._update_progress(
                        "Rendering and encoding video...",
                        progress,
                        f"Frame {frame_num}/{total_frames} ({detail_percent:.1f}%)",
                        detail_percent
                    )

                # Clear cache every 500 frames to avoid memory bloat
                if frame_num % 500 == 0 and frame_num > 0:
                    self._frame_cache.clear()

            # Close stdin to signal end of input
            process.stdin.close()
            self._update_progress("Finalizing video encoding...", 95)

            # Print cache statistics
            total_frames_requested = self._cache_hits + self._cache_misses
            if total_frames_requested > 0:
                cache_hit_rate = (self._cache_hits / total_frames_requested) * 100
                print(f"\nFrame cache statistics:")
                print(f"  Total frames: {total_frames_requested}")
                print(f"  Cache hits: {self._cache_hits} ({cache_hit_rate:.1f}%)")
                print(f"  Actual renders: {self._cache_misses}")
                print(f"  Performance boost: {self._cache_hits / max(self._cache_misses, 1):.1f}x fewer renders")

            # Wait for FFmpeg to finish
            process.communicate()

            if process.returncode != 0:
                raise RuntimeError(f"FFmpeg encoding failed with return code: {process.returncode}")

        except BrokenPipeError as e:
            # FFmpeg finished early (probably due to -shortest flag)
            # This is normal - audio may be shorter than calculated frames
            if 'process' in locals():
                try:
                    process.communicate(timeout=2)
                    # Check if FFmpeg actually succeeded despite the broken pipe
                    if process.returncode == 0:
                        # Success! FFmpeg finished normally
                        print("Video encoding completed (FFmpeg finished early)")
                        return
                    else:
                        # Actually failed
                        raise RuntimeError(f"FFmpeg encoding failed (returncode: {process.returncode})")
                except subprocess.TimeoutExpired:
                    process.kill()
                    raise RuntimeError(f"FFmpeg encoding hung (broken pipe)")
            raise RuntimeError(f"Video encoding failed: {e}")
        except Exception as e:
            if 'process' in locals():
                process.kill()
            raise RuntimeError(f"Video encoding failed: {e}")

    def _encode_video(
        self,
        frames_dir: str,
        audio_path: str,
        output_path: str,
        fps: int
    ) -> None:
        """
        Encode video from frames using FFmpeg.

        Args:
            frames_dir: Directory containing frame images
            audio_path: Path to audio file
            output_path: Output video path
            fps: Frames per second
        """
        # Try to use GPU encoding for much faster processing
        # Falls back to CPU if GPU not available or incompatible
        video_codec = 'libx264'
        codec_preset = 'veryfast'  # Much faster than 'medium'

        # Check if GPU is compatible and NVIDIA GPU encoder is available
        try:
            import torch
            gpu_compatible = False

            if torch.cuda.is_available():
                try:
                    capability = torch.cuda.get_device_capability(0)
                    major, minor = capability
                    # Only use GPU encoding if capability >= 7.0
                    if major >= 7:
                        gpu_compatible = True
                    else:
                        print(f"GPU detected (capability {major}.{minor}) but too old for reliable encoding")
                        print("Using CPU encoding (libx264) instead")
                except Exception:
                    pass

            # Only try GPU encoding if GPU is compatible
            if gpu_compatible:
                import subprocess
                result = subprocess.run(
                    ['ffmpeg', '-hide_banner', '-encoders'],
                    capture_output=True,
                    text=True,
                    timeout=2
                )
                if 'h264_nvenc' in result.stdout:
                    video_codec = 'h264_nvenc'
                    codec_preset = 'p4'  # NVENC preset (p1=fastest, p7=slowest)
                    print("Using GPU encoding (h264_nvenc) for faster video generation")
        except Exception:
            pass

        ffmpeg_cmd = [
            'ffmpeg',
            '-y',  # Overwrite output file
            '-framerate', str(fps),
            '-i', os.path.join(frames_dir, 'frame_%06d.png'),
            '-i', audio_path,
            '-c:v', video_codec,
            '-preset', codec_preset,
            '-crf', '25',  # Slightly lower quality but faster (was 23)
            '-c:a', 'aac',
            '-b:a', '192k',
            '-pix_fmt', 'yuv420p',
            '-shortest',  # Stop when shortest stream ends
            '-threads', '0',  # Use all CPU cores
            output_path
        ]

        try:
            subprocess.run(
                ffmpeg_cmd,
                check=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg encoding failed: {e.stderr.decode()}")
        except FileNotFoundError:
            raise RuntimeError(
                "FFmpeg not found. Please install FFmpeg and ensure it's in your PATH."
            )


# Predefined gradient presets
GRADIENT_PRESETS = {
    'blue_purple': ((30, 60, 114), (142, 45, 226)),
    'sunset': ((255, 94, 77), (255, 149, 0)),
    'ocean': ((0, 76, 155), (0, 164, 189)),
    'forest': ((34, 139, 34), (0, 100, 0)),
    'fire': ((255, 69, 0), (178, 34, 34)),
    'night': ((25, 25, 112), (72, 61, 139)),
}
