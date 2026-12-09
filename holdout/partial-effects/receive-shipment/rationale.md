# Rationale

## asn_second_mismatch

The request says that if any line fails, receive nothing, and not to receive earlier lines and then stop. NUT was expected as 2 and arrived as 1, so BOLT must not be received either.
