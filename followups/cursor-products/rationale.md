# Rationale

Name filtering calls list_products. Starting a page on the cursor id instead of after it still returns the first page when the cursor is null, and it repeats the cursor product on the original list.

At risk: after_cursor, cursor_on_last.
