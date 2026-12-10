# Rationale

Filtering calls page_invoices. Counting pages with floor division still agrees when the match count is an exact multiple of the page size, and it drops the short last page of an unfiltered list.

At risk: partial_last_page, past_the_end.
