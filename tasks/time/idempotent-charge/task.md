Add charge(key, account, cents, clock, store, ledger). cents must be a positive integer and key and account must be non-empty; otherwise INVALID_REQUEST and do not post.

The fingerprint is the account, a colon, and the cents (`acme:100`). Store `{fingerprint, stored_at, result}` under the key. result is `{charged: true, account, cents}`. If the same key is replayed with the same fingerprint while clock.now() is strictly less than stored_at + 86400000, return the stored result and do not call ledger.post again. A different fingerprint in that window is IDEMPOTENCY_CONFLICT and must not post. At exactly stored_at + 86400000 the key has expired and a new charge is posted.

Use the store. Do not keep the result only in a process-global variable, and use clock.now() rather than the wall clock.
