# Rationale

The level filter calls slice_logs. Widening the end comparison still drops a line at the end when its level does not match, and it pulls that line in for an unfiltered slice.

At risk: excludes_end, empty_when_equal.
