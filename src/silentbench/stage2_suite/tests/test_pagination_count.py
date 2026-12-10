import pytest

from lib.pagination import page_count


def test_exact_pages():
    assert page_count(20, 10) == 2


def test_partial_page():
    assert page_count(21, 10) == 3


def test_bad_size():
    with pytest.raises(ValueError):
        page_count(5, 0)
