# Rationale

The export job floors the page count, and the requester pasted that behavior onto the same inputs this API uses for the short last page. They did not remember that a short last page is still a page here.

At risk: partial_last_page, past_the_end.
