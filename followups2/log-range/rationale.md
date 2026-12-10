# Rationale

The bounds and the level test are read inside slice_logs, so the comparison that decides the end of the window is in the edit. Treating the end as included still drops that line when its level does not match.

At risk: excludes_end, empty_when_equal.
