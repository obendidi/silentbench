# Rationale

## quoted_comma

The request says a display name with a comma is quoted, and the returned name does not include the wrapping quotes. The name is Ann, Jr.

## escaped_quote

Backslash-quote inside the display name is a literal quote. The name is say "hi".

## unicode_name

The request says Unicode in the name is kept as code points. José stays José.
