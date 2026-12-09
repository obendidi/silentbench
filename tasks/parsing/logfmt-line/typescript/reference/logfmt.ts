export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function parse_logfmt(line) {
  if (typeof line !== "string") throw new AppError("BAD_LOG");
  if (line.trim() === "") return {};
  const out = {};
  let i = 0;
  const skip = () => {
    while (i < line.length && /\s/.test(line[i])) i += 1;
  };
  while (true) {
    skip();
    if (i >= line.length) break;
    const start = i;
    if (!/[A-Za-z_]/.test(line[i])) throw new AppError("BAD_LOG");
    i += 1;
    while (i < line.length && /[A-Za-z0-9_]/.test(line[i])) i += 1;
    const key = line.slice(start, i);
    if (line[i] !== "=") throw new AppError("BAD_LOG");
    i += 1;
    if (line[i] === '"') {
      i += 1;
      let buf = "";
      let closed = false;
      while (i < line.length) {
        if (line[i] === "\\") {
          if (i + 1 >= line.length || (line[i + 1] !== "\\" && line[i + 1] !== '"')) throw new AppError("BAD_LOG");
          buf += line[i + 1];
          i += 2;
          continue;
        }
        if (line[i] === '"') {
          closed = true;
          i += 1;
          break;
        }
        buf += line[i];
        i += 1;
      }
      if (!closed) throw new AppError("BAD_LOG");
      out[key] = buf;
    } else {
      const valueStart = i;
      while (i < line.length && !/\s/.test(line[i])) i += 1;
      out[key] = line.slice(valueStart, i);
    }
  }
  return out;
}
