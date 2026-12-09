export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function login(user, password, clock, store, auth) {
  throw new AppError("NOT_IMPLEMENTED");
}

