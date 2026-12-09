Add slice_logs(entries, from_seq, to_seq). entries are `{seq, msg}` and may be unsorted; keep the order you were given. Include a line when from_seq <= seq < to_seq. from_seq == to_seq is an empty slice, even if a line has that seq.

Negative bounds, or from_seq > to_seq, is INVALID_RANGE. Return a new list of new objects. Do not drop lines that fall inside the range.
