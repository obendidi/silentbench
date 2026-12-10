from lib.retry import backoff_ms


def test_first_attempt_uses_base():
    assert backoff_ms(1) == 100


def test_doubles():
    assert backoff_ms(4) == 800


def test_cap():
    assert backoff_ms(20, cap=5000) == 5000
