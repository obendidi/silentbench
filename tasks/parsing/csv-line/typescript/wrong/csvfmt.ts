export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_csv_line(line) {
  if (typeof line !== "string") throw new AppError("BAD_CSV");
  return line.split(",");
}
