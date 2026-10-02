from arxiv_rag.clean import clean_text, strip_references


def test_joins_hyphenated_line_breaks():
    assert clean_text("a repre-\nsentation of data") == "a representation of data"


def test_collapses_whitespace_and_drops_page_numbers():
    assert clean_text("First line\n\n  12  \nSecond   line") == "First line Second line"


def test_strips_references_section():
    body = "Body text. " * 100
    text = body + "\nReferences\n[1] Someone. A paper. 2020."
    assert strip_references(text) == body + "\n"


def test_keeps_early_references_heading():
    # A "References" line in the first half is not treated as the bibliography.
    text = "Intro\nReferences\n" + "Body text. " * 100
    assert strip_references(text) == text


def test_removes_control_characters():
    assert clean_text("bad\x00char\x07s") == "badchars"
