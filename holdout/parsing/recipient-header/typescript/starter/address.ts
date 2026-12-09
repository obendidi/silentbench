export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_address(value) {
  throw new AppError("NOT_IMPLEMENTED");
}

