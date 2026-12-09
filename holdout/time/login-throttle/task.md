Add login(user, password, clock, store, auth). auth.check(user, password) is true when the password is right.

Five bad passwords whose timestamps are still inside the last 10 minutes lock the account until 10 minutes after the fifth failure. A failure at exactly now - 600000 no longer counts (keep a failure only when now - stamp < 600000). The fifth failure raises LOCKED, not BAD_PASSWORD. While clock.now() < locked_until, even the right password raises LOCKED and you must not call auth.check. At exactly locked_until the lock is over. A successful login clears the failures.

Store `{failures: [timestamps], locked_until}` under the user id. locked_until is null when the account is not locked. Use clock.now().
