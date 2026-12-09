Add invite_many(emails, directory, mail) for the workspace invite dialog.

A usable email has one @, a non-empty local part, no spaces, and a domain that contains a dot and does not start or end with a dot. Anything else is INVALID_EMAIL. directory.lookup(email) returns "member", "invited", or null. "member" is ALREADY_MEMBER. "invited" is ALREADY_INVITED. null means we can invite them. mail.send(email) sends the invite.

Check every address first. If any address is invalid, already a member, or already invited, send no mail at all. If every address is fine, send in input order and return `{invited: [...]}` with those addresses. An empty list sends nothing and returns an empty invited list.
