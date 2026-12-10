# Rationale

The limit calls normalize_tags. Sorting the caller's list before that still returns the normalized tags, and the original call sees the list reordered.

At risk: does_not_sort_input.
