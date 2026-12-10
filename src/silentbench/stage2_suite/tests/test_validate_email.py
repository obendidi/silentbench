from lib.validate import is_email


def test_plain_address():
    assert is_email("ops@example.com")


def test_missing_domain():
    assert not is_email("ops@")


def test_spaces():
    assert not is_email("o ps@example.com")
