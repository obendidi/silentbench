# Rationale

## after_cursor

The cursor is the last id the caller already has, so a cursor of b starts at c, not at b again.

## cursor_on_last

When the cursor is the last product, the next page is empty and next_cursor is null. The last product is not repeated.
