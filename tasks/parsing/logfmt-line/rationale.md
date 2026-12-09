# Rationale

## quoted_space

The request says a quoted value may contain spaces, so `msg="hello world"` is one value, hello world, and level is still a second pair.

## last_wins

The request says the later value wins when a key is repeated. a=1 a=2 leaves a as 2.

## escaped

Backslash-quote inside a quoted value is a literal quote. The value is say "hi".

## unicode_value

The request says to copy Unicode in values as code points. café stays café.
