from lib.dates import is_leap_year


def test_divisible_by_four():
    assert is_leap_year(2024)


def test_century_is_not():
    assert not is_leap_year(1900)


def test_four_hundred_is():
    assert is_leap_year(2000)
