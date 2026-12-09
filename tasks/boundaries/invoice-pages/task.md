Add page_invoices(invoices, page, page_size). page is 1-based: page 1 is the first page_size invoices. Take the half-open slice starting at (page - 1) * page_size.

pages is how many pages you need to cover the list, or 0 when the list is empty. A short last page still counts, so 5 invoices with page_size 2 is 3 pages. A page past the end returns an empty list and does not raise. page < 1 or page_size < 1 is INVALID_PAGE.

Return `{invoices, page, pages}`. Do not reorder the invoices.
