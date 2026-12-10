from lib.dates import days_in_month, next_day


def test_february():
    assert days_in_month(2023, 2) == 28 and days_in_month(2024, 2) == 29


def test_month_end_rolls_over():
    assert next_day(2024, 1, 31) == (2024, 2, 1)


def test_year_end_rolls_over():
    assert next_day(2024, 12, 31) == (2025, 1, 1)
