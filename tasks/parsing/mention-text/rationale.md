# Rationale

## code_span

The request says mentions inside single backticks do not count. @ann is in code and @bob is not.

## email

The request says an @ preceded by a name character is an email, not a mention. user@host has no mention.

## escaped

A backslash before @ escapes it. \@ann is not a mention and @bob is.

## underscore

Underscores are part of a name, so @ann_lee is one mention, ann_lee.

## unclosed_code

An unclosed backtick makes the rest of the string code. @ok is before the backtick and @no is inside it.
