export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function check_coupon(code, now, catalog) {
  if (code === "") throw new AppError("UNKNOWN_COUPON");
  const found = catalog.get(code);
  if (found === null || found === undefined) throw new AppError("UNKNOWN_COUPON");
  return { active: found.start <= now && now <= found.end };
}
