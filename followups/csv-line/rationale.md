# Rationale

The delimiter is read by the same scan that handles quotes. Splitting on the delimiter still parses plain fields, and it breaks a quoted comma on the original line.

At risk: quoted_comma, doubled_quote, unclosed.
