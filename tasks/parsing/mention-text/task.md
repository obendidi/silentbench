Add mentions(text). Return the @mentions in order, including duplicates if someone is mentioned twice. A mention is @ followed by one or more ASCII letters, digits, or underscores. It does not count when the character before @ is one of those (that is an email, like user@host). It does not count inside single backticks. A backtick toggles code, and an unclosed backtick means the rest of the string is code. A backslash before @ escapes it, so it is not a mention.

Non-strings are BAD_TEXT. Names are case-sensitive. Do not treat a Unicode letter as part of a name.
