# Rationale

The leading token is skipped in the same loop that reads values, so the value reader is in the edit. Treating quotes as ordinary characters still reads bare pairs after a timestamp.

At risk: quoted_space, escaped.
