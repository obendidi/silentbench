# Rationale

A client retried on the exact timestamp and got a second charge. The requester asked to treat that instant as still the same request and did not remember that the key expires on that millisecond.

At risk: expired.
