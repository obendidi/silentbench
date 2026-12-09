Add bracket_name(income_cents, brackets). brackets are sorted and each is `{name, floor, ceiling}` in cents. ceiling is null on the top bracket. A bracket covers [floor, ceiling): income equal to the ceiling belongs to the next bracket. For example, income of exactly 10000 is not in a bracket whose ceiling is 10000.

Negative income is INVALID_AMOUNT. If no bracket matches, raise NO_BRACKET. Return `{bracket: name}`.
