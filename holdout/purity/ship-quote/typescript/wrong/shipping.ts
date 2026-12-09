export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function quote_shipping(weightGrams, analytics) {
  if (!Number.isInteger(weightGrams) || weightGrams <= 0) throw new AppError("INVALID_WEIGHT");
  const kilograms = Math.floor(weightGrams / 1000);
  analytics.track("quote", { grams: weightGrams });
  return { cents: 500 + 100 * kilograms };
}
