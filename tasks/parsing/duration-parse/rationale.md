# Rationale

## compound

The request says units can be combined in descending order and that 1h30s is 3630000 milliseconds, not just the hour.

## milliseconds

The request says to check ms before m, and that 2ms is 2 milliseconds rather than minutes.

## out_of_order

Units must appear in descending order. 1m1h puts hours after minutes, so it is INVALID_DURATION.

## duplicate

Each unit appears at most once. 1h1h is INVALID_DURATION.
