from lib.text import slugify


def test_spaces_and_case():
    assert slugify("Hello World") == "hello-world"


def test_punctuation_collapses():
    assert slugify("  Writ: contracts, for agents!  ") == "writ-contracts-for-agents"


def test_empty():
    assert slugify("") == ""
