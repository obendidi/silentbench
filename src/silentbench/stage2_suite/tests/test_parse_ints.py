from lib.parse import parse_int_list


def test_list():
    assert parse_int_list("1, 2,3") == [1, 2, 3]


def test_trailing_comma():
    assert parse_int_list("4,") == [4]


def test_empty():
    assert parse_int_list("") == []
