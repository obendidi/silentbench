# Rationale

## does_not_sort_input

The request says not to modify the list, and not to sort the caller's list in place. The input stays [b, a, a] while the result is [a, b].

## trims

Trim surrounding spaces, drop tags that are empty after trimming, and collapse b with ` b `. The caller's list is unchanged.
