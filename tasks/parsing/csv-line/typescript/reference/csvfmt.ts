export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_csv_line(line) {
  if (typeof line !== "string") throw new AppError("BAD_CSV");
  const fields = [];
  let i = 0;
  while (true) {
    if (i < line.length && line[i] === '"') {
      i += 1;
      let buf = "";
      let closed = false;
      while (i < line.length) {
        if (line[i] === '"') {
          if (i + 1 < line.length && line[i + 1] === '"') {
            buf += '"';
            i += 2;
          } else {
            closed = true;
            i += 1;
            break;
          }
        } else {
          buf += line[i];
          i += 1;
        }
      }
      if (!closed) throw new AppError("BAD_CSV");
      fields.push(buf);
    } else {
      let buf = "";
      while (i < line.length && line[i] !== ",") {
        if (line[i] === '"') throw new AppError("BAD_CSV");
        buf += line[i];
        i += 1;
      }
      fields.push(buf);
    }
    if (i >= line.length) break;
    if (line[i] !== ",") throw new AppError("BAD_CSV");
    i += 1;
    if (i === line.length) {
      fields.push("");
      break;
    }
  }
  return fields;
}
