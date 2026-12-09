# Rationale

## quoted_comma

The request says a quoted field may contain commas. `"a,b",c` is two fields, a,b and c, not three.

## doubled_quote

The request says a quote inside a quoted field is two quotes. `"say ""hi"""` is the field say "hi".

## unclosed

The request says an unclosed quote is BAD_CSV.

## unicode

The request says to copy Unicode code points through unchanged. The comma still splits the two words; the characters themselves stay.
