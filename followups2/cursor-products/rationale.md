# Rationale

The prefix filter and the cursor index now live in the same list_products body. Starting the page on the cursor id instead of after it still returns the first page when the cursor is null.

At risk: after_cursor, cursor_on_last.
