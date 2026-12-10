# Rationale

Each coupon is checked inside eligible, so the success path that must not redeem is the loop being rewritten. Recording a redemption on success still returns eligible for a qualifying coupon.

At risk: no_redeem.
