from lib.ids import encode


def test_zero():
    assert encode(0) == "0"


def test_base36():
    assert encode(35) == "z" and encode(36) == "10"
