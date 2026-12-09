# Rationale

## back_to_back

The request says [0, 30) and [30, 50) do not overlap. A booking that starts at the previous end is allowed.

## ends_at_start

Half-open windows also allow a booking that ends exactly where the existing one starts.
