export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function eligible(userId, coupon, clock, flags, redemptions) {
  if (flags.enabled("coupons") !== true) throw new AppError("NOT_ELIGIBLE");
  const now = clock.now();
  if (now < coupon.start || now >= coupon.end) throw new AppError("NOT_ELIGIBLE");
  if (coupon.used_by.includes(userId)) throw new AppError("ALREADY_USED");
  redemptions.redeem(userId, coupon.code);
  return { eligible: true };
}
