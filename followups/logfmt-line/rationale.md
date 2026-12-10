# Rationale

The timestamp skip sits in front of the same value reader. Treating quotes as ordinary characters still reads bare pairs after a timestamp, and it splits a quoted value that contains a space.

At risk: quoted_space, escaped.
