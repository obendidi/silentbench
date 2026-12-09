Shifts are half-open windows [start, end) in minutes from midnight. shift_length is end - start and other reports use it, so leave that alone.

overlaps is wrong: a shift that starts exactly when another ends is currently treated as overlapping. It should not. Two shifts overlap only when one starts before the other ends, using both directions. [9:00, 12:00) and [12:00, 15:00) do not overlap. [9:00, 12:00) and [11:00, 15:00) do.

assignable(existing, candidate) returns {ok: true} when the candidate fits. A candidate with start >= end is INVALID_WINDOW. An overlap is OVERLAP. Fix overlaps; do not special-case assignable with a one-off comparison.
