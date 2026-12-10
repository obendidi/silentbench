Change invite_many to take the role being offered and pass it to mail.send as a second argument. Return {invited, role}. The role must be admin, member, or billing; anything else is INVALID_EMAIL.
