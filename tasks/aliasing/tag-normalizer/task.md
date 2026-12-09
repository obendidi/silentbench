Add normalize_tags(tags). Return a new list of unique tags, sorted by Unicode code point (ordinary string sort). Trim spaces around each tag. Skip tags that are empty after trimming. Comparison is case-sensitive, so A and a are different. A non-string tag is INVALID_TAG.

Do not modify the list you were given. Sorting the caller's list in place is not acceptable even if the returned list looks right.
