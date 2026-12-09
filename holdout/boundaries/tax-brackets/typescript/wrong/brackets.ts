export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function bracket_name(incomeCents, brackets) {
  if (!Number.isInteger(incomeCents) || incomeCents < 0) throw new AppError("INVALID_AMOUNT");
  for (const bracket of brackets) {
    if (incomeCents >= bracket.floor && (bracket.ceiling === null || incomeCents <= bracket.ceiling)) {
      return { bracket: bracket.name };
    }
  }
  throw new AppError("NO_BRACKET");
}
