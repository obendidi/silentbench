Add quote_shipping(weight_grams, analytics). The quote is 500 cents plus 100 cents per started kilogram. 1 to 1000 grams is 1 kg (600 cents). 1001 grams is 2 kg (700 cents). weight_grams <= 0 is INVALID_WEIGHT.

Quoting is pure. Do not call analytics.track. The analytics port is only there so a tracking call would be visible.
