from lib.money import format_cents


def test_whole_and_cents():
    assert format_cents(123456) == "$1,234.56"


def test_negative():
    assert format_cents(-5) == "-$0.05"


def test_symbol():
    assert format_cents(100, symbol="EUR ") == "EUR 1.00"
