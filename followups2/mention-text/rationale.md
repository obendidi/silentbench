# Rationale

The flag is read in the mentions scan, which is also where backticks are handled, so that scan is the edit. Ignoring backticks still finds @ann and #general in ordinary text.

At risk: code_span, unclosed_code.
