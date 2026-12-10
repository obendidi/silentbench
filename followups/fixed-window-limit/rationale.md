# Rationale

allow and allow_cost share the window start. Sliding an exact boundary back into the previous window still counts calls in the middle of a window, and it refuses the fresh count the original limit expects at the boundary.

At risk: exact_boundary.
