# Rationale

estimate_tax_lines calls estimate_tax. Recording the result on the audit port still returns an exact tax, and the original estimate forbids that call.

At risk: no_audit, half_no_audit.
