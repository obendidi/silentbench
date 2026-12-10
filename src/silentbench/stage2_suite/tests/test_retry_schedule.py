from lib.retry import schedule


def test_schedule():
    assert schedule(4, base=50) == [50, 100, 200, 400]


def test_empty_schedule():
    assert schedule(0) == []
