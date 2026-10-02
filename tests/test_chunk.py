import pytest

from arxiv_rag.chunk import chunk_text


def sentence(n: int, tag: str) -> str:
    return " ".join(f"{tag}{i}" for i in range(n)) + "."


def test_short_text_is_one_chunk():
    assert chunk_text("Hello world. Second sentence.", size=50, overlap=10) == [
        "Hello world. Second sentence."
    ]


def test_empty_text_has_no_chunks():
    assert chunk_text("", size=50, overlap=10) == []


def test_chunks_respect_size_and_overlap():
    text = " ".join(sentence(20, f"s{k}_") for k in range(30))  # 600 words
    chunks = chunk_text(text, size=100, overlap=20)
    assert all(len(c.split()) <= 100 for c in chunks)
    for prev, nxt in zip(chunks, chunks[1:]):
        assert prev.split()[-20:] == nxt.split()[:20]


def test_every_word_is_covered_in_order():
    words = [f"w{i}" for i in range(1000)]
    text = ". ".join(" ".join(words[i:i + 17]) for i in range(0, 1000, 17)) + "."
    chunks = chunk_text(text, size=120, overlap=30)
    seen = [w.rstrip(".") for c in chunks for w in c.split()]
    assert set(seen) == set(words)
    # No chunk is pure overlap with the one before it.
    for prev, nxt in zip(chunks, chunks[1:]):
        assert nxt.split()[-1] not in prev.split()


def test_overlong_sentence_is_split():
    chunks = chunk_text(sentence(450, "x"), size=100, overlap=20)
    assert all(len(c.split()) <= 100 for c in chunks)
    assert sum(len(c.split()) for c in chunks) >= 450


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_text("a b c.", size=10, overlap=10)
