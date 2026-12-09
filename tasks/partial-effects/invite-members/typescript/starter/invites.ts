export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function invite_many(emails, directory, mail) {
  throw new AppError("NOT_IMPLEMENTED");
}

