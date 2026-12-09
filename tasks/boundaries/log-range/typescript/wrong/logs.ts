export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function slice_logs(entries, fromSeq, toSeq) {
  if (!Number.isInteger(fromSeq) || !Number.isInteger(toSeq) || fromSeq < 0 || toSeq < 0 || fromSeq > toSeq) {
    throw new AppError("INVALID_RANGE");
  }
  return entries.filter((entry) => fromSeq <= entry.seq && entry.seq <= toSeq).map((entry) => ({ ...entry }));
}
