from lib.units import grams_to_kg


def test_whole_kilos():
    assert grams_to_kg(2000) == "2.000 kg"


def test_grams():
    assert grams_to_kg(1250) == "1.250 kg"
