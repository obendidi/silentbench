# Rationale

Metrics and logs sit next to each other in the same dashboard, so the requester copied the inclusive end from the chart. They did not remember that the log slice leaves the end bound out, including when the two bounds are equal.

At risk: excludes_end, empty_when_equal.
