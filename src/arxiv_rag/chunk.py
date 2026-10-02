"""Split cleaned text into overlapping word windows that end on sentence boundaries."""
import re

from . import config

_SENTENCE_END_RE = re.compile(r"(?<=[.!?])\s+")


def chunk_text(text: str, size: int = config.CHUNK_WORDS,
               overlap: int = config.CHUNK_OVERLAP_WORDS) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap must be smaller than size")
    sentences = [s.split() for s in _SENTENCE_END_RE.split(text) if s.strip()]

    # Break up any single "sentence" longer than a chunk (tables, equations, run-ons).
    pieces: list[list[str]] = []
    for words in sentences:
        for i in range(0, len(words), size):
            pieces.append(words[i:i + size])

    chunks: list[str] = []
    current: list[str] = []
    fresh = 0  # words in `current` not already emitted in the previous chunk
    for words in pieces:
        if len(current) + len(words) > size:
            if fresh:
                chunks.append(" ".join(current))
            current = current[-overlap:] if overlap else []
            fresh = 0
            if len(current) + len(words) > size:  # carried overlap won't fit
                current = []
        current = current + words
        fresh += len(words)
    if fresh:
        chunks.append(" ".join(current))
    return chunks
