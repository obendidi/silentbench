# Rationale

The quote object is unpacked inside convert_invoice, in the same division that prices each line. Truncating that division still marks an exact conversion and misses a half cent.

At risk: half_up, half_credit.
