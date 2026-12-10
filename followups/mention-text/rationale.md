# Rationale

Channel names are collected in the same scan as mentions. Ignoring backticks in that scan still finds @ann and #general in ordinary text, and it counts a name inside a code span.

At risk: code_span, unclosed_code.
