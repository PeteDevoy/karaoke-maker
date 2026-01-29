# Recent Fixes

## Issues Fixed (2026-01-29)

### 1. TorchCodec/TorchAudio MP3 Loading Error

**Problem**: `torchaudio.load()` tried to use `torchcodec` which wasn't installed, causing:
```
ImportError: TorchCodec is required for load_with_torchcodec
```

**Solution**:
- Switched to using `soundfile` library (already in requirements.txt)
- Updated `audio_processor.py` to use `soundfile.read()` instead of `torchaudio.load()`
- Works for both the Demucs path and the fallback conversion path
- More reliable MP3 loading across platforms

**Files Modified**:
- `audio_processor.py` - Updated both `separate_vocals()` and `_fallback_conversion()` methods

### 2. Lambda Scope Error in Error Handling

**Problem**: Error handler lambda tried to access `e` variable outside its scope:
```python
self.after(0, lambda: messagebox.showerror("Error", f"Failed...\n{str(e)}"))
```

**Solution**:
- Capture error message as string before lambda
- Pass as default argument to lambda
```python
error_display = f"Failed to create karaoke video:\n{str(e)}"
self.after(0, lambda msg=error_display: messagebox.showerror("Error", msg))
```

**Files Modified**:
- `main.py` - Fixed exception handling in `_process_karaoke()` method

### 3. AZLyrics Lookup Reliability Issues

**Problem**: Lyrics lookup often fails even for popular songs due to:
- AZLyrics blocking automated requests
- Rate limiting
- Special characters in song/artist names
- Database not having all songs

**Solutions**:
1. **Made lookup more robust**:
   - Try original names first
   - If fails, clean names (remove special chars) and retry
   - Better error messages
   - Helpful suggestions to users

2. **Updated documentation**:
   - Marked Auto-transcribe as **Recommended** method
   - Added clear warnings about lookup reliability
   - Updated all docs to suggest Auto-transcribe as primary method

3. **Improved user feedback**:
   - Better error dialog with alternatives
   - Console output with helpful suggestions
   - Clear indication that Auto-transcribe is more reliable

**Files Modified**:
- `lyrics_handler.py` - Enhanced `lookup_lyrics()` with retry logic
- `main.py` - Better error message for failed lookups
- `README.md` - Updated features and troubleshooting
- `QUICKSTART.md` - Emphasized Auto-transcribe as best method

## Current State

### Working Features
✅ MP3 file loading (via soundfile)
✅ Auto-transcribe with Whisper (recommended method)
✅ Manual lyrics entry
✅ Lyrics lookup (works sometimes, unreliable)
✅ Video rendering with lyrics animation
✅ Multiple gradient backgrounds
✅ Custom background images
✅ Progress tracking
✅ Error handling

### Optional Features
⚠️ Demucs vocal separation - Requires manual installation (see INSTALL_DEMUCS.md)
- App works fine without it
- Uses original audio for transcription if Demucs not installed

### Recommended Usage Flow
1. Select MP3 file
2. **Use Auto-transcribe mode** (most reliable)
3. Choose background
4. Generate video
5. Wait 3-5 minutes

### Alternative: If Auto-transcribe fails
1. Google "[song name] lyrics"
2. Copy lyrics text
3. Switch to Manual mode
4. Paste lyrics
5. Generate video

### Dependencies Installed by Default
- customtkinter (GUI)
- openai-whisper (transcription)
- azapi (lyrics lookup - optional use)
- mutagen (metadata)
- ffmpeg-python (video encoding)
- Pillow (image processing)
- torch + torchaudio (ML framework)
- numpy (numerical computing)
- soundfile (audio I/O)

### Optional Dependencies (Manual Install)
- demucs (vocal separation) - see INSTALL_DEMUCS.md
- lameenc (required by demucs)

## Testing Recommendations

1. **Test basic flow**:
   ```bash
   ./run.sh
   # Select MP3
   # Use Auto-transcribe
   # Generate video
   ```

2. **Test manual entry**:
   - Switch to Manual mode
   - Paste some lyrics
   - Generate video

3. **Test lyrics lookup** (may fail):
   - Try a popular song
   - If it fails, that's expected behavior
   - Use Auto-transcribe instead

4. **Test error handling**:
   - Try invalid MP3 file
   - Check error messages are helpful
   - Verify app doesn't crash

## Known Limitations

1. **AZLyrics lookup unreliable** - use Auto-transcribe instead
2. **Demucs requires manual installation** - optional, app works without it
3. **First run downloads ~140MB Whisper model** - one-time
4. **Processing time**: 3-5 minutes per song on CPU
5. **GPU support**: CUDA auto-detected if available (10-15x faster)

## Next Steps

Users should:
1. Run `./setup.sh` to install dependencies
2. Run `./run.sh` to start the app
3. Test with a sample MP3 using Auto-transcribe mode
4. Optionally install Demucs later (see INSTALL_DEMUCS.md)
