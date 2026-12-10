from lib.ids import decode, encode


def test_round_trip():
    assert all(decode(encode(n)) == n for n in [1, 99, 123456, 2**40])
