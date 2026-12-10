# Rationale

accept_events calls accept_event. Closing the window with <= still drops an immediate duplicate, and it keeps the event closed at the original exact boundary.

At risk: exact_window.
