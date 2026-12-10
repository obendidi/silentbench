# Rationale

tax_lines calls tax_cents, so a rewrite of that division while adding line items can truncate a half cent.

At risk: half_cent_up, half_cent_credit.
