export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function validate_cart(cart, clock, inventory, reservations) {
  throw new AppError("NOT_IMPLEMENTED");
}

