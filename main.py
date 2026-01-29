#!/usr/bin/env python3
"""Karaoke Maker - Main GUI Application."""

import os
import sys
import threading
import queue
from pathlib import Path
from typing import Optional
import customtkinter as ctk
from tkinter import filedialog, messagebox
import traceback

from audio_processor import VocalSeparator
from lyrics_handler import LyricsHandler
from alignment import LyricsAligner
from video_renderer import VideoRenderer, GRADIENT_PRESETS
from utils import extract_metadata, ensure_dir, sanitize_filename


# Set appearance mode and color theme
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class KaraokeMakerApp(ctk.CTk):
    """Main application window."""

    def __init__(self):
        super().__init__()

        self.title("Karaoke Maker")
        self.geometry("800x900")
        self.resizable(True, True)

        # State variables
        self.mp3_path = None
        self.lyrics_text = None
        self.lyrics_mode = ctk.StringVar(value="auto")
        self.gradient_preset = ctk.StringVar(value="blue_purple")
        self.background_image_path = None
        self.processing = False
        self.cancel_requested = False

        # Progress queue for thread communication
        self.progress_queue = queue.Queue()

        # Create UI
        self._create_ui()

        # Start progress monitoring
        self.after(100, self._check_progress_queue)

    def _create_ui(self):
        """Create the user interface."""
        # Main container
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)

        # Title
        title_label = ctk.CTkLabel(
            main_frame,
            text="Karaoke Maker",
            font=ctk.CTkFont(size=24, weight="bold")
        )
        title_label.pack(pady=(0, 20))

        # File selection section
        self._create_file_section(main_frame)

        # Lyrics mode selection
        self._create_lyrics_mode_section(main_frame)

        # Artist/Title fields (for lookup mode)
        self._create_lookup_fields(main_frame)

        # Lyrics text area
        self._create_lyrics_section(main_frame)

        # Background selection
        self._create_background_section(main_frame)

        # Action buttons
        self._create_action_buttons(main_frame)

        # Progress section
        self._create_progress_section(main_frame)

    def _create_file_section(self, parent):
        """Create file selection section."""
        file_frame = ctk.CTkFrame(parent)
        file_frame.pack(fill="x", pady=(0, 20))

        label = ctk.CTkLabel(
            file_frame,
            text="MP3 File",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        label.pack(anchor="w", padx=10, pady=(10, 5))

        # File display and browse button
        button_frame = ctk.CTkFrame(file_frame)
        button_frame.pack(fill="x", padx=10, pady=(0, 10))

        self.file_label = ctk.CTkLabel(
            button_frame,
            text="No file selected",
            anchor="w"
        )
        self.file_label.pack(side="left", fill="x", expand=True, padx=(0, 10))

        browse_btn = ctk.CTkButton(
            button_frame,
            text="Browse",
            command=self._browse_file,
            width=100
        )
        browse_btn.pack(side="right")

    def _create_lyrics_mode_section(self, parent):
        """Create lyrics mode selection section."""
        mode_frame = ctk.CTkFrame(parent)
        mode_frame.pack(fill="x", pady=(0, 20))

        label = ctk.CTkLabel(
            mode_frame,
            text="Lyrics Source",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        label.pack(anchor="w", padx=10, pady=(10, 5))

        radio_frame = ctk.CTkFrame(mode_frame)
        radio_frame.pack(fill="x", padx=10, pady=(0, 10))

        modes = [
            ("Auto-transcribe (using AI)", "auto"),
            ("Lookup online", "lookup"),
            ("Enter manually", "manual")
        ]

        for text, value in modes:
            radio = ctk.CTkRadioButton(
                radio_frame,
                text=text,
                variable=self.lyrics_mode,
                value=value,
                command=self._on_mode_change
            )
            radio.pack(side="left", padx=10)

    def _create_lookup_fields(self, parent):
        """Create artist/title input fields for lookup mode."""
        self.lookup_frame = ctk.CTkFrame(parent)
        # Initially hidden

        fields_frame = ctk.CTkFrame(self.lookup_frame)
        fields_frame.pack(fill="x", padx=10, pady=10)

        # Artist field
        artist_label = ctk.CTkLabel(fields_frame, text="Artist:")
        artist_label.grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)

        self.artist_entry = ctk.CTkEntry(fields_frame, width=300)
        self.artist_entry.grid(row=0, column=1, sticky="ew", pady=5)

        # Title field
        title_label = ctk.CTkLabel(fields_frame, text="Title:")
        title_label.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)

        self.title_entry = ctk.CTkEntry(fields_frame, width=300)
        self.title_entry.grid(row=1, column=1, sticky="ew", pady=5)

        # Lookup button
        lookup_btn = ctk.CTkButton(
            fields_frame,
            text="Lookup Lyrics",
            command=self._lookup_lyrics,
            width=120
        )
        lookup_btn.grid(row=2, column=1, sticky="e", pady=5)

        fields_frame.columnconfigure(1, weight=1)

    def _create_lyrics_section(self, parent):
        """Create lyrics text area."""
        lyrics_frame = ctk.CTkFrame(parent)
        lyrics_frame.pack(fill="both", expand=True, pady=(0, 20))

        label = ctk.CTkLabel(
            lyrics_frame,
            text="Lyrics",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        label.pack(anchor="w", padx=10, pady=(10, 5))

        self.lyrics_textbox = ctk.CTkTextbox(
            lyrics_frame,
            height=200,
            wrap="word"
        )
        self.lyrics_textbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.lyrics_textbox.configure(state="disabled")

    def _create_background_section(self, parent):
        """Create background selection section."""
        bg_frame = ctk.CTkFrame(parent)
        bg_frame.pack(fill="x", pady=(0, 20))

        label = ctk.CTkLabel(
            bg_frame,
            text="Background",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        label.pack(anchor="w", padx=10, pady=(10, 5))

        controls_frame = ctk.CTkFrame(bg_frame)
        controls_frame.pack(fill="x", padx=10, pady=(0, 10))

        # Gradient preset dropdown
        preset_label = ctk.CTkLabel(controls_frame, text="Gradient:")
        preset_label.pack(side="left", padx=(0, 10))

        gradient_menu = ctk.CTkOptionMenu(
            controls_frame,
            variable=self.gradient_preset,
            values=list(GRADIENT_PRESETS.keys()),
            width=150
        )
        gradient_menu.pack(side="left", padx=(0, 20))

        # Custom image button
        custom_btn = ctk.CTkButton(
            controls_frame,
            text="Custom Image",
            command=self._browse_background,
            width=120
        )
        custom_btn.pack(side="left")

        self.bg_image_label = ctk.CTkLabel(controls_frame, text="")
        self.bg_image_label.pack(side="left", padx=10)

    def _create_action_buttons(self, parent):
        """Create action buttons."""
        button_frame = ctk.CTkFrame(parent)
        button_frame.pack(fill="x", pady=(0, 20))

        self.generate_btn = ctk.CTkButton(
            button_frame,
            text="Generate Karaoke Video",
            command=self._generate_karaoke,
            height=40,
            font=ctk.CTkFont(size=14, weight="bold"),
            state="disabled"
        )
        self.generate_btn.pack(side="left", fill="x", expand=True, padx=(10, 5))

        self.cancel_btn = ctk.CTkButton(
            button_frame,
            text="Cancel",
            command=self._cancel_processing,
            height=40,
            state="disabled"
        )
        self.cancel_btn.pack(side="right", padx=(5, 10))

    def _create_progress_section(self, parent):
        """Create progress display section."""
        progress_frame = ctk.CTkFrame(parent)
        progress_frame.pack(fill="x")

        self.progress_label = ctk.CTkLabel(
            progress_frame,
            text="Ready",
            anchor="w"
        )
        self.progress_label.pack(fill="x", padx=10, pady=(10, 5))

        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.pack(fill="x", padx=10, pady=(0, 10))
        self.progress_bar.set(0)

    def _browse_file(self):
        """Open file browser for MP3 selection."""
        filename = filedialog.askopenfilename(
            title="Select MP3 File",
            filetypes=[("MP3 files", "*.mp3"), ("All files", "*.*")]
        )

        if filename:
            self.mp3_path = filename
            self.file_label.configure(text=os.path.basename(filename))
            self.generate_btn.configure(state="normal")

            # Try to extract metadata for lookup mode
            artist, title = extract_metadata(filename)
            if artist:
                self.artist_entry.delete(0, "end")
                self.artist_entry.insert(0, artist)
            if title:
                self.title_entry.delete(0, "end")
                self.title_entry.insert(0, title)

    def _browse_background(self):
        """Open file browser for background image."""
        filename = filedialog.askopenfilename(
            title="Select Background Image",
            filetypes=[
                ("Image files", "*.png *.jpg *.jpeg"),
                ("All files", "*.*")
            ]
        )

        if filename:
            self.background_image_path = filename
            self.bg_image_label.configure(text=os.path.basename(filename))

    def _on_mode_change(self):
        """Handle lyrics mode change."""
        mode = self.lyrics_mode.get()

        if mode == "manual":
            self.lyrics_textbox.configure(state="normal")
            self.lookup_frame.pack_forget()
        elif mode == "lookup":
            self.lyrics_textbox.configure(state="disabled")
            self.lookup_frame.pack(fill="x", pady=(0, 20), before=self.lyrics_textbox.master)
        else:  # auto
            self.lyrics_textbox.configure(state="disabled")
            self.lookup_frame.pack_forget()

    def _lookup_lyrics(self):
        """Look up lyrics online."""
        artist = self.artist_entry.get().strip()
        title = self.title_entry.get().strip()

        if not artist or not title:
            messagebox.showwarning(
                "Missing Information",
                "Please enter both artist and title."
            )
            return

        # Run lookup in thread
        def lookup_thread():
            try:
                handler = LyricsHandler(progress_callback=self._update_progress)
                lyrics = handler.lookup_lyrics(artist, title)

                if lyrics:
                    self.lyrics_textbox.configure(state="normal")
                    self.lyrics_textbox.delete("1.0", "end")
                    self.lyrics_textbox.insert("1.0", lyrics)
                    self.lyrics_textbox.configure(state="disabled")
                    self._update_progress("Lyrics loaded", 100)
                else:
                    self._update_progress("Lyrics not found", 100)
                    messagebox.showinfo(
                        "Lyrics Not Found",
                        "AZLyrics lookup failed. This is common due to rate limiting.\n\n"
                        "Recommended alternatives:\n"
                        "1. Use Auto-transcribe mode (most reliable)\n"
                        "2. Copy lyrics from any website and use Manual entry\n\n"
                        "Auto-transcribe works for 95% of songs and is more accurate!"
                    )
            except Exception as e:
                self._update_progress("Lookup failed", 100)
                messagebox.showerror("Error", f"Lyrics lookup failed: {str(e)}")

        thread = threading.Thread(target=lookup_thread, daemon=True)
        thread.start()

    def _update_progress(self, message: str, percent: float):
        """Update progress (thread-safe via queue)."""
        self.progress_queue.put((message, percent))

    def _check_progress_queue(self):
        """Check progress queue and update UI."""
        try:
            while True:
                message, percent = self.progress_queue.get_nowait()
                self.progress_label.configure(text=message)
                self.progress_bar.set(percent / 100.0)
        except queue.Empty:
            pass

        # Schedule next check
        self.after(100, self._check_progress_queue)

    def _generate_karaoke(self):
        """Start karaoke video generation."""
        if not self.mp3_path:
            messagebox.showwarning("No File", "Please select an MP3 file first.")
            return

        mode = self.lyrics_mode.get()

        if mode == "manual":
            lyrics_text = self.lyrics_textbox.get("1.0", "end").strip()
            if not lyrics_text:
                messagebox.showwarning(
                    "No Lyrics",
                    "Please enter lyrics or switch to auto-transcribe mode."
                )
                return

        # Ask for output location
        default_name = os.path.splitext(os.path.basename(self.mp3_path))[0]
        default_name = sanitize_filename(default_name) + "_karaoke.mp4"

        output_path = filedialog.asksaveasfilename(
            title="Save Karaoke Video",
            defaultextension=".mp4",
            initialfile=default_name,
            filetypes=[("MP4 files", "*.mp4"), ("All files", "*.*")]
        )

        if not output_path:
            return

        # Disable generate button, enable cancel
        self.generate_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.processing = True
        self.cancel_requested = False

        # Run processing in thread
        thread = threading.Thread(
            target=self._process_karaoke,
            args=(output_path,),
            daemon=True
        )
        thread.start()

    def _process_karaoke(self, output_path: str):
        """Process karaoke video in background thread."""
        temp_dir = None

        try:
            # Create temp directory
            import tempfile
            temp_dir = tempfile.mkdtemp(prefix="karaoke_")

            # Step 1: Separate vocals
            if self.cancel_requested:
                return

            self._update_progress("Separating vocals...", 0)
            separator = VocalSeparator(progress_callback=self._update_progress)
            vocals_path, instrumental_path = separator.separate_vocals(
                self.mp3_path,
                temp_dir
            )
            separator.cleanup()

            # Step 2: Get lyrics with timestamps
            if self.cancel_requested:
                return

            mode = self.lyrics_mode.get()
            aligned_lyrics = None

            if mode == "auto":
                # Auto-transcribe
                self._update_progress("Auto-transcribing lyrics...", 0)
                handler = LyricsHandler(progress_callback=self._update_progress)
                aligned_lyrics = handler.transcribe_with_timestamps(vocals_path)
                handler.cleanup()

            elif mode == "lookup":
                # Lookup then align
                lyrics_text = self.lyrics_textbox.get("1.0", "end").strip()
                if lyrics_text:
                    self._update_progress("Aligning lyrics to audio...", 0)
                    aligner = LyricsAligner(progress_callback=self._update_progress)
                    aligned_lyrics = aligner.align_lyrics_to_audio(
                        lyrics_text,
                        vocals_path
                    )
                    aligner.cleanup()
                else:
                    raise ValueError("No lyrics available for alignment")

            else:  # manual
                # Get manual lyrics and align
                lyrics_text = self.lyrics_textbox.get("1.0", "end").strip()
                self._update_progress("Aligning lyrics to audio...", 0)
                aligner = LyricsAligner(progress_callback=self._update_progress)
                aligned_lyrics = aligner.align_lyrics_to_audio(
                    lyrics_text,
                    vocals_path
                )
                aligner.cleanup()

            # Step 3: Render video
            if self.cancel_requested:
                return

            if not aligned_lyrics:
                raise ValueError("No lyrics available for video generation")

            self._update_progress("Rendering karaoke video...", 0)

            renderer = VideoRenderer(progress_callback=self._update_progress)

            # Get background settings
            gradient_colors = GRADIENT_PRESETS.get(self.gradient_preset.get())

            # Use instrumental track (no vocals) for karaoke video
            renderer.generate_karaoke_video(
                instrumental_path,  # Use instrumental, not original MP3!
                aligned_lyrics,
                output_path,
                background_image=self.background_image_path,
                gradient_colors=gradient_colors
            )

            self._update_progress("Karaoke video created successfully!", 100)

            # Show success message
            self.after(0, lambda: messagebox.showinfo(
                "Success",
                f"Karaoke video created:\n{output_path}"
            ))

        except Exception as e:
            error_msg = f"Error: {str(e)}\n\n{traceback.format_exc()}"
            error_display = f"Failed to create karaoke video:\n{str(e)}"
            print(error_msg)
            self._update_progress(f"Error: {str(e)}", 0)
            self.after(0, lambda msg=error_display: messagebox.showerror(
                "Error",
                msg
            ))

        finally:
            # Clean up
            if temp_dir and os.path.exists(temp_dir):
                import shutil
                shutil.rmtree(temp_dir, ignore_errors=True)

            # Re-enable buttons
            self.after(0, lambda: self.generate_btn.configure(state="normal"))
            self.after(0, lambda: self.cancel_btn.configure(state="disabled"))
            self.processing = False

    def _cancel_processing(self):
        """Request cancellation of current processing."""
        self.cancel_requested = True
        self._update_progress("Cancelling...", 0)


def main():
    """Main entry point."""
    app = KaraokeMakerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
