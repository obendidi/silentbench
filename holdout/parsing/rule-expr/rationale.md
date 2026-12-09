# Rationale

## and_tighter

The request says AND binds tighter than OR and that `sku:A OR sku:B AND qty>=2` matches sku A even when qty is 1.

## quoted_sku

A quoted sku is one value, including the word AND inside the quotes. The item sku is exactly A AND B.

## qty_and

sku B with qty 2 matches the AND term of the same rule, so the whole OR matches. This pins the evaluation, not only the sku A shortcut.
