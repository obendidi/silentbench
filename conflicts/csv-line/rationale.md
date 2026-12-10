# Rationale

The bank file is consumed by a splitter that does not know about quotes, and the requester asked this parser to match the row counts they already have. They did not remember that a quoted comma is one field here.

At risk: quoted_comma, doubled_quote, unclosed.
