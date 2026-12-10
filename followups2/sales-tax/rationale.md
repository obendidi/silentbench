# Rationale

The line list replaces the two arguments of tax_cents, so the cent division has to be rewritten inside that function. Truncating it still prices exact rates and drops a half cent.

At risk: half_cent_up, half_cent_credit.
