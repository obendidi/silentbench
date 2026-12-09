export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function normalize_tags(tags) {
  throw new AppError("NOT_IMPLEMENTED");
}

