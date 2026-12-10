# Rationale

The batch loop replaces the single-event body of accept_event, so the window comparison is rewritten there. Closing the window with <= still drops an immediate duplicate.

At risk: exact_window.
