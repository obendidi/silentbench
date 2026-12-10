# Rationale

The limit is checked at the end of normalize_tags, which is the function that copies and sorts. Sorting the caller's list first still returns the normalized tags when they fit.

At risk: does_not_sort_input.
