export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function validate_cart(cart, clock, inventory, reservations) {
  if (!cart.length) throw new AppError("EMPTY_CART");
  const now = clock.now();
  for (const line of cart) {
    if (!Number.isInteger(line.qty) || line.qty <= 0) throw new AppError("INVALID_QTY");
    if (inventory.exists(line.sku) !== true) throw new AppError("UNKNOWN_SKU");
    const window = inventory.window(line.sku);
    if (now < window.start || now >= window.end) throw new AppError("OUTSIDE_WINDOW");
    reservations.hold(line.sku, line.qty);
  }
  return { ok: true };
}
