# Rationale

## inputs_stay

The request says not to modify either cart. After merging, the left line is still qty 1 and the right lines are still qty 2 and 1.

## bad_qty_keeps_inputs

INVALID_QTY must not be a reason to edit the inputs. Both carts are unchanged when the right cart has qty 0.
