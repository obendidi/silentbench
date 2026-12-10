# Rationale

The register used to have a separate send step, and the requester folded it into render. They did not remember that rendering is not supposed to call mail.send.

At risk: no_mail, pads_cents.
