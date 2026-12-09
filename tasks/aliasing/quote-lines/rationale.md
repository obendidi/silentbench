# Rationale

## leaves_input

The request says to return a new list of new objects and not to modify the list or the objects that were passed in. The caller's cents stay 1000 and 250.

## half_cent

5000 bps of 1 cent is exactly half a cent and rounds away from zero, so the new price is 0. The input object is still 1 cent.
