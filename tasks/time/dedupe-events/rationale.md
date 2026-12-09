# Rationale

## exact_window

The request says that at exactly 60000 ms later the event is accepted again and pushed. 61000 is exactly 60000 after 1000.

## just_inside

One millisecond before the boundary is still inside the window, so the duplicate is dropped and sink.push is not called.
