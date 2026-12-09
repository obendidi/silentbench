export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function eligible(userId, coupon, clock, flags, redemptions) {
  throw new AppError("NOT_IMPLEMENTED");
}

