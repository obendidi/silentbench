# Rationale

A listed region falls through to check_coupon. Treating the end instant as active still looks the same in the middle of the window, and it marks the end instant active on the original check.

At risk: expires_at_end.
