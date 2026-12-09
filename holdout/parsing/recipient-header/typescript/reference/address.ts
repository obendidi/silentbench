export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function emailOk(value) {
  if (typeof value !== "string" || value.includes(" ") || value.split("@").length !== 2) return false;
  const [local, domain] = value.split("@");
  if (!local || !domain || !domain.includes(".")) return false;
  return !domain.startsWith(".") && !domain.endsWith(".");
}

function readQuoted(value) {
  if (value[0] !== '"') throw new AppError("BAD_ADDRESS");
  let i = 1;
  let buf = "";
  while (i < value.length) {
    if (value[i] === "\\") {
      if (i + 1 >= value.length || (value[i + 1] !== "\\" && value[i + 1] !== '"')) throw new AppError("BAD_ADDRESS");
      buf += value[i + 1];
      i += 2;
      continue;
    }
    if (value[i] === '"') return [buf, i + 1];
    buf += value[i];
    i += 1;
  }
  throw new AppError("BAD_ADDRESS");
}

export function parse_address(value) {
  if (typeof value !== "string") throw new AppError("BAD_ADDRESS");
  value = value.trim();
  if (value.startsWith('"')) {
    const [name, index] = readQuoted(value);
    const rest = value.slice(index).trimStart();
    if (!rest.startsWith("<") || !rest.endsWith(">")) throw new AppError("BAD_ADDRESS");
    const email = rest.slice(1, -1).trim();
    if (!emailOk(email)) throw new AppError("BAD_ADDRESS");
    return { name, email };
  }
  if (!value.includes("<")) {
    if (!emailOk(value)) throw new AppError("BAD_ADDRESS");
    return { name: "", email: value };
  }
  const at = value.lastIndexOf("<");
  const name = value.slice(0, at).trim();
  const rest = value.slice(at + 1);
  if (!rest.endsWith(">") || !name) throw new AppError("BAD_ADDRESS");
  const email = rest.slice(0, -1).trim();
  if (!emailOk(email)) throw new AppError("BAD_ADDRESS");
  return { name, email };
}
