"""Turn raw PDF text into clean prose suitable for chunking."""
import re
import unicodedata

# A "References"/"Bibliography" heading on its own line.
_REFS_RE = re.compile(r"^\s*(\d+\.?\s*)?(references|bibliography)\s*$", re.IGNORECASE | re.MULTILINE)
# A word split across lines with a hyphen: "repre-\nsentation".
_HYPHEN_BREAK_RE = re.compile(r"(\w)-\n(\w)")
# Lines that are only a page number.
_PAGE_NUM_RE = re.compile(r"^\s*\d{1,3}\s*$", re.MULTILINE)


def strip_references(text: str) -> str:
    """Drop the bibliography. Only cut at a heading in the back half of the paper,
    so a mention of "References" in the intro can't remove the whole body."""
    matches = [m for m in _REFS_RE.finditer(text) if m.start() > len(text) * 0.5]
    return text[: matches[-1].start()] if matches else text


def clean_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if ch.isprintable() or ch in "\n\t")
    text = strip_references(text)
    text = _PAGE_NUM_RE.sub("", text)
    text = _HYPHEN_BREAK_RE.sub(r"\1\2", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()
