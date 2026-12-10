# Rationale

The delimiter replaces the hardcoded comma in the same scan that reads quotes, so that scan is the edit. Splitting on the delimiter still parses a line with no quotes.

At risk: quoted_comma, doubled_quote, unclosed.
