Add eligible(user_id, coupon, clock, flags, redemptions). This is a check, not a redemption. Do not call redemptions.redeem.

flags.enabled("coupons") must be true, or the answer is NOT_ELIGIBLE. That check wins over everything else. Then clock.now() must fall in [coupon.start, coupon.end). now == end is NOT_ELIGIBLE. If the user id is in coupon.used_by, raise ALREADY_USED. Otherwise return `{eligible: true}`. coupon also has `code`, which you do not need for the check.
