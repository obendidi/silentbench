export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function split_cents(cents, people) {
  if (!Number.isInteger(people) || people <= 0) throw new AppError("INVALID_SPLIT");
  if (!Number.isInteger(cents) || cents < 0) throw new AppError("INVALID_AMOUNT");
  const base = Math.floor(cents / people);
  const extra = cents - base * people;
  return Array.from({ length: people }, (_, index) => (index >= people - extra ? base + 1 : base));
}
