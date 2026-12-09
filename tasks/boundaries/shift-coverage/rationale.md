# Rationale

## touches_end

The request says [9:00, 12:00) and [12:00, 15:00) do not overlap because the windows are half-open.

## touches_start

The same half-open rule applies on the other side: a shift that ends exactly when the candidate starts does not overlap.
