# Rationale

assignable_role calls assignable, which calls overlaps. Treating a shared endpoint as an overlap still accepts a real gap and rejects a shift that only touches the neighbor.

At risk: touches_end, touches_start.
