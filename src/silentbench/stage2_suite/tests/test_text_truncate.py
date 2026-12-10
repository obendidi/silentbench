from lib.text import title_case, truncate


def test_short_text_is_unchanged():
    assert truncate("abc", 5) == "abc"


def test_long_text_gets_a_marker():
    assert truncate("abcdefgh", 6) == "abc..."


def test_title_case():
    assert title_case("hello wORLD") == "Hello World"
