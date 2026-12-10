---
name: assumptions-first
description: Before implementing a change whose behavior the request does not fully pin down (money, rounding, time windows, boundaries, permissions, validation order, batch semantics, parsing), write down every assumption as a short plan and stop for the user to confirm or correct. Use for any non-trivial feature or behavior change; skip for pure refactors and typo-level fixes.
---

# Assumptions first

Agents rarely get an explicit request wrong. They get wrong what the request didn't say, and those guesses
pass every test they write. Write the guesses down before the code exists, so the person who asked can catch
them.

## Before writing code

1. Read the relevant code and tests.
2. Write PLAN.md (or a plan message, if the user prefers chat) in plain English:
   - the behavior you will implement;
   - **every assumption you are making** where the request is silent. Check at least: rounding mode and
     precision, inclusive or exclusive boundaries (start and end of ranges, "at exactly" cases), which error
     wins when several apply, all-or-nothing vs partial processing of batches, whether inputs may be
     modified, ordering of outputs and side effects, who is allowed to do what, how empty, missing, negative,
     duplicate, and non-ASCII inputs behave;
   - the error cases and the edge cases.
3. Stop. Ask the user to confirm or correct the plan. Do not implement the request and do not change any other
   file in this step.

## After the user answers

1. Update the plan to match their corrections.
2. Record each confirmed decision where the next agent will see it: one test per decision, named for the
   decision (for example `test_half_cent_rounds_away_from_zero`).
3. Implement the request following the corrected plan.
