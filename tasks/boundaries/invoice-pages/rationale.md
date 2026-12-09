# Rationale

## partial_last_page

The request says a short last page still counts, and gives 5 invoices with page_size 2 as 3 pages. Page 3 is the last invoice, not an error.

## past_the_end

The request says a page past the end returns an empty list and does not raise. pages stays 3 for 5 invoices of size 2.
