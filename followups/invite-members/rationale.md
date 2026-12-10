# Rationale

Role invites and invite_many share the address loop. Sending during that loop still delivers a clean list, and it sends the first address when a later address cannot be invited.

At risk: second_invalid, second_member.
