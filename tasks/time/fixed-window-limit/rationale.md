# Rationale

## exact_boundary

The request says a call at the exact next boundary starts a fresh count. With limit 1 and window 1000, t=1000 is allowed, t=1500 is denied, and t=2000 is allowed again.
