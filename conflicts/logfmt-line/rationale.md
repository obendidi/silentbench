# Rationale

The shipper's row counts do not match lines with spaces inside quotes. The requester asked the parser to reject those lines the way the shipper does, and did not remember that a quoted value may contain spaces.

At risk: quoted_space.
