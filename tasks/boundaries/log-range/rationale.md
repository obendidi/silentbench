# Rationale

## excludes_end

The range is half-open: seq equal to to_seq is not included. Line 5 is the end bound of [1, 5) and stays out.

## empty_when_equal

The request says from_seq == to_seq is an empty slice even when a line has that seq. Line 5 is not returned for [5, 5).
