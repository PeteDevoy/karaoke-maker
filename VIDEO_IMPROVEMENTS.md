# Video Rendering Improvements

## Recent Changes (2026-01-29)

### Lyrics Display Enhancements

#### 1. **Much Larger Font Size**
- **Before**: Font size 72 (too small on 1920x1080)
- **After**: Font size 120 (highly visible and readable)
- Takes up ~50-70% of screen width

#### 2. **Proper Line Layout**
- **Before**: Words stacked vertically (one per line)
- **After**: Words arranged horizontally in proper lines
- Automatic word wrapping
- Shows 2-3 lines at a time

#### 3. **Better Text Visibility**
- Added black outline/shadow around text
- Better contrast against backgrounds
- Professional karaoke look

#### 4. **Optimized Timing Window**
- **Before**: Showed 10 seconds of lyrics (too much text)
- **After**: Shows 1 second before + 6 seconds after current position
- Keeps focus on current and upcoming words
- Reduces clutter

#### 5. **Color Coding**
- **Yellow**: Currently singing word (highlighted)
- **White**: Upcoming words (not yet sung)
- **Light Gray**: Past words (already sung)

## Current Settings

```python
Font Size: 120pt
Max Line Width: 70% of screen width (1344px on 1920x1080)
Visible Lines: 2-3 at a time
Line Height: 1.5x font size (180px spacing)
Text Outline: 2px black shadow
```

## Layout

```
┌─────────────────────────────────────┐
│                                     │
│                                     │
│          Wonder if you              │  ← Previous/current line
│          think about it             │  ← Current line (word highlighted)
│          half as much               │  ← Upcoming line
│                                     │
│                                     │
└─────────────────────────────────────┘
```

## Future Enhancements (Ideas)

- [ ] Configurable font size in GUI
- [ ] Multiple font choices
- [ ] Different color schemes
- [ ] Adjustable number of visible lines
- [ ] Text animations (fade in/out, bounce, etc.)
- [ ] Customizable text outline thickness
- [ ] Support for background text box (semi-transparent)
- [ ] Syllable-level highlighting (more advanced)

## Testing the Changes

Generate a new video with:
```bash
./run-cpu.sh
# or
./run.sh
```

The new larger lyrics should be much more readable!

## Customization

To adjust font size, edit `video_renderer.py`:

```python
# Line 106: Change font size
font_size = 120  # Increase for larger, decrease for smaller

# Line 111: Change max line width
max_line_width = int(width * 0.7)  # Change 0.7 to adjust (0.5 = 50%, 0.8 = 80%)

# Line 118: Change number of visible lines
visible_lines = lines[:3]  # Change 3 to show more/fewer lines
```

## Performance Note

Larger text and outlines require slightly more rendering time, but the impact is minimal (~5-10 seconds longer for a 4-minute song).
