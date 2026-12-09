# Rationale

## copy

The request says to return a new schedule and not to modify the schedule or its shift objects. The caller's s1 worker stays null.

## overlap_unchanged

s1 [0, 10) overlaps Sam's [9, 12). That is CONFLICT, and the input schedule is unchanged rather than half-updated.

## touching_ok

The request says touching ends do not conflict. [10, 20) may be assigned to Sam, who already has [0, 10).
