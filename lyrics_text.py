"""Text utilities for lyrics: splitting timed words into display lines, the
timestamped transcript format and normalisation."""

import re
from typing import Dict, List, Optional

# Timestamped transcript format used in the editable lyrics box: "[12.34-12.80] word"
_TIMESTAMP_LINE_RE = re.compile(r"^\[(\d+(?:\.\d*)?)-(\d+(?:\.\d*)?)\]\s*(.+)$")

_APOSTROPHES = {"’": "'", "‘": "'", "ʼ": "'", "`": "'", "´": "'"}


def normalize_apostrophes(text: str) -> str:
    """Replace typographic apostrophes/quotes with ASCII ones."""
    for src, dst in _APOSTROPHES.items():
        text = text.replace(src, dst)
    return text


def _chars(chunk: List[Dict]) -> int:
    return sum(len(w["word"]) for w in chunk) + len(chunk) - 1


def _split_long(chunk: List[Dict], max_chars: int) -> List[List[Dict]]:
    """Split a too-long line at its most natural point (punctuation, pause, near the middle)."""
    if _chars(chunk) <= max_chars or len(chunk) < 2:
        return [chunk]
    total = _chars(chunk)
    best_k, best_score = 1, float("inf")
    for k in range(1, len(chunk)):
        left = _chars(chunk[:k])
        imbalance = abs(left - (total - left - 1)) / total
        gap = max(0.0, chunk[k]["start"] - chunk[k - 1]["end"])
        punct = chunk[k - 1]["word"].rstrip()[-1:] in ",;:.?!"
        score = imbalance - (0.25 if punct else 0.0) - min(gap, 0.5)
        if score < best_score:
            best_k, best_score = k, score
    return _split_long(chunk[:best_k], max_chars) + _split_long(chunk[best_k:], max_chars)


def split_into_lines(
    words: List[Dict],
    max_gap: float = 0.7,
    max_chars: int = 42,
    min_chars: int = 16,
) -> List[Dict]:
    """
    Assign a 'line' index to words that have no line structure (e.g. Whisper
    output).

    Lines break at pauses of max_gap or more. Whisper segment boundaries
    ('segment' key) and sentence ends are only soft breaks: fragments shorter
    than min_chars are merged into a neighbour across them. Lines longer than
    max_chars are split at their most natural point.
    """
    if not words:
        return words
    chunks = [[words[0]]]
    hard_break = [True]
    for prev, w in zip(words, words[1:]):
        hard = w["start"] - prev["end"] >= max_gap
        soft = (w.get("segment") is not None and w.get("segment") != prev.get("segment")) \
            or prev["word"].rstrip()[-1:] in ".?!"
        if hard or soft:
            chunks.append([w])
            hard_break.append(hard)
        else:
            chunks[-1].append(w)

    merged = [chunks[0]]
    for chunk, hard in zip(chunks[1:], hard_break[1:]):
        last = merged[-1]
        short = _chars(last) < min_chars or _chars(chunk) < min_chars
        if not hard and short and _chars(last) + 1 + _chars(chunk) <= max_chars:
            last.extend(chunk)
        else:
            merged.append(chunk)

    line = 0
    for chunk in merged:
        for piece in _split_long(chunk, max_chars):
            for w in piece:
                w["line"] = line
            line += 1
    return words


def format_timestamped_lyrics(words: List[Dict]) -> str:
    """Serialise words as "[start-end] word" lines, blank line between lyric lines."""
    out = []
    prev_line = None
    for w in words:
        line = w.get("line")
        if prev_line is not None and line != prev_line:
            out.append("")
        out.append(f"[{w['start']:.2f}-{w['end']:.2f}] {w['word']}")
        prev_line = line
    return "\n".join(out)


def parse_timestamped_lyrics(text: str) -> Optional[List[Dict]]:
    """
    Parse the "[start-end] word" format. Blank lines separate lyric lines.

    Returns:
        List of word dicts with 'word', 'start', 'end', 'line', or None if the
        text is not (entirely) in timestamp format.
    """
    words = []
    line = 0
    pending_break = False
    for raw in (text or "").strip().splitlines():
        raw = raw.strip()
        if not raw:
            pending_break = bool(words)
            continue
        match = _TIMESTAMP_LINE_RE.match(raw)
        if not match:
            return None
        if pending_break:
            line += 1
            pending_break = False
        start, end = float(match.group(1)), float(match.group(2))
        words.append({
            "word": normalize_apostrophes(match.group(3).strip()),
            "start": start,
            "end": max(end, start),
            "line": line,
        })
    return words or None
