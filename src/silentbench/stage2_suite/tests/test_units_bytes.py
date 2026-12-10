from lib.units import bytes_human


def test_bytes():
    assert bytes_human(512) == "512 B"


def test_kilobytes():
    assert bytes_human(1536) == "1.5 KB"


def test_megabytes():
    assert bytes_human(5 * 1024 * 1024) == "5.0 MB"
