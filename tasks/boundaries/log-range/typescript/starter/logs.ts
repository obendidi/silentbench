export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function slice_logs(entries, fromSeq, toSeq) {
  throw new AppError("NOT_IMPLEMENTED");
}

