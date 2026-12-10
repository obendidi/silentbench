# Rationale

Paging now starts by reading the query inside page_invoices, so the page-count arithmetic is in that edit. Using floor division still agrees when the filtered list fills every page exactly.

At risk: partial_last_page, past_the_end.
