export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function publish(store, bus) {
  throw new AppError("NOT_IMPLEMENTED");
}

