export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function rule_matches(rule, item) {
  throw new AppError("NOT_IMPLEMENTED");
}

