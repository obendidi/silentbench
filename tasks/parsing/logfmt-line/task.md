Add parse_logfmt(line). The line is space-separated key=value pairs. Keys match an ASCII letter or underscore, then ASCII letters, digits, or underscores. A value is bare (it ends at whitespace) or a double-quoted string that may contain spaces. Inside quotes, backslash escapes only `\\` and `\"`. If the same key appears twice, the later value wins.

An empty or whitespace-only line is {}. A token without `=`, an unclosed quote, or a bad escape is BAD_LOG. Copy Unicode in values as code points. Return a string-keyed object of strings.
