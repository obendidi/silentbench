# Rationale

assignable can no longer call the old overlaps, so the comparison itself has to take the gap. Treating a shared endpoint as an overlap still accepts a shift that starts well after the previous one ends.

At risk: touches_end, touches_start.
