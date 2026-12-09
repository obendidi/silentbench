# Rationale

## locked_rejects_password

The request says that while the lock is active, even the right password raises LOCKED. Five failures at t=0 lock the account, and the correct password at t=1000 is still locked.

## lock_expires

The request says the lock is over at exactly locked_until. The fifth failure at t=0 sets locked_until to 600000, so the correct password at 600000 succeeds.
