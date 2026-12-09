# Rationale

## and_tighter

The request says AND binds tighter than OR and spells out that `status:paid OR tier:gold AND total>=50` means status:paid OR (tier:gold AND total>=50).

## parens_flip

Parentheses group, so `(status:paid OR tier:gold) AND total>10` is the OR inside the AND, the opposite of the default precedence.

## quoted_and

A quoted value is one string. `AND` inside quotes is not an operator, so the value is `a AND b`.

## escaped_quote

The request says backslash escapes a quote inside a string. The value is say, a space, a quote, hi, a quote.
