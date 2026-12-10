from lib.validate import is_sku


def test_valid():
    assert is_sku("PEN-0001")


def test_lowercase_prefix():
    assert not is_sku("pen-0001")


def test_short_number():
    assert not is_sku("PEN-01")
