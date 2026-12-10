Change estimate_tax to take a list of lines {amount_cents, rate_bps} and return {taxes, total}. A bad line is INVALID_TAX. An empty list returns no taxes and total 0.
