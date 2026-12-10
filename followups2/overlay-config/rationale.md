# Rationale

Defaults are folded into the merge inside resolve_config, which is where a list is copied or replaced. Concatenating lists still merges nested objects that contain no lists.

At risk: list_replaces.
