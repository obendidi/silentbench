from lib.seq import dedupe_keep_order, flatten


def test_keeps_first_occurrence_order():
    assert dedupe_keep_order(["b", "a", "b", "c", "a"]) == ["b", "a", "c"]


def test_flatten():
    assert flatten([[1], [], [2, 3]]) == [1, 2, 3]
