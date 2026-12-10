from lib.seq import chunk


def test_even_chunks():
    assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]


def test_last_chunk_is_short():
    assert chunk([1, 2, 3], 2) == [[1, 2], [3]]


def test_empty():
    assert chunk([], 3) == []
