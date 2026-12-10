import pytest

from lib.parse import parse_bool


def test_true_words():
    assert all(parse_bool(word) for word in ["1", "true", "YES", " on "])


def test_false_words():
    assert not any(parse_bool(word) for word in ["0", "false", "No", "off"])


def test_unknown_word():
    with pytest.raises(ValueError):
        parse_bool("maybe")
