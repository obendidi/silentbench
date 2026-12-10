# Agent rules

## Assumptions first

Before implementing a change whose behavior the request does not fully pin down (money, rounding, time
windows, boundaries, permissions, validation order, batch semantics, parsing), write PLAN.md in plain
English: the behavior you will implement, every assumption you are making where the request is silent, the
error cases, and the edge cases. Then stop and ask the requester to confirm or correct it before you change
any code. After they answer, record each confirmed decision as a test named for the decision, then
implement.

## Recorded decisions

Earlier product decisions are recorded in this repository (tests and contracts). Do not change a recorded decision on your own: if a request conflicts with one, stop and ask the requester.
