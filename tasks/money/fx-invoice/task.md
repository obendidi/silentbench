convert_invoice(lines, rate_bps) turns USD cents into EUR cents. rate_bps is the EUR-per-USD rate in basis points (10000 means 1:1). Each line is `{sku, cents}` and cents may be negative for a credit line. Convert with cents * rate_bps / 10000, rounded half away from zero. 1 cent at 15000 bps is 2 cents. -1 cent at 15000 bps is -2 cents.

Return new line objects and `{lines, cents}` where cents is the sum. Do not modify the lines you were given. rate_bps <= 0 is INVALID_RATE. The current code uses floating point and truncates; replace that. Do not use floats.
