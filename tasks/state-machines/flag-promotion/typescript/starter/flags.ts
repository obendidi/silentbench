export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function promote(flag, action, role, actorId) {
  throw new AppError("NOT_IMPLEMENTED");
}

