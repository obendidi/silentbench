Add parse_filter(text) for the invoice search box. AND binds tighter than OR, like SQL: `status:paid OR tier:gold AND total>=50` means status:paid OR (tier:gold AND total>=50). Parentheses group. A single comparison is returned as itself, not wrapped. AND becomes `{type: "and", factors: [...]}` and OR becomes `{type: "or", terms: [...]}`.

A comparison is `{type: "cmp", field, op, value}`. `field:value` is op "=" with a string value. The value is an ASCII identifier or a double-quoted string. Inside quotes, backslash escapes only `\\` and `\"`. Numeric ops are >=, <=, >, <, and =, and the value is an integer (a leading minus is allowed). AND and OR are uppercase words. Spaces around operators are optional.

Empty or whitespace-only text is EMPTY_QUERY. Anything that does not fit, including a dangling colon, is BAD_QUERY. Fields and bare values are ASCII. Quoted text is copied as Unicode code points.
