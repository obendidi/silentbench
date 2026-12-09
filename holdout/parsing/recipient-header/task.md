Add parse_address(value) for one mailbox. Return `{name, email}`. A bare email has an empty name. Otherwise the display name comes before an email in angle brackets. A display name that contains a comma or a quote is wrapped in double quotes. Inside those quotes, backslash escapes only `\\` and `\"`. Unicode in the name is kept as code points.

An email is one @, a non-empty local part, no spaces, and a domain with a dot that does not start or end with a dot. Anything else is BAD_ADDRESS.
