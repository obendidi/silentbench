from lib.money import format_cents, parse_cents


def test_parse_decimal():
    assert parse_cents("12.34") == 1234


def test_parse_thousands_and_sign():
    assert parse_cents("-1,000.5") == -100050


def test_round_trip():
    assert parse_cents(format_cents(98765, symbol="")) == 98765
