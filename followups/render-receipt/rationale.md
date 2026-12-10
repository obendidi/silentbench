# Rationale

The html wrapper calls render_receipt. Sending that text through mail still returns the same block, and the original render forbids mail.send.

At risk: no_mail, pads_cents.
