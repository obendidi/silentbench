export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function emailOk(value) {
  return typeof value === "string" && value.split("@").length === 2 && !value.includes(" ");
}

export function parse_address(value) {
  if (typeof value !== "string") throw new AppError("BAD_ADDRESS");
  value = value.trim();
  if (!value.includes("<")) {
    if (!emailOk(value)) throw new AppError("BAD_ADDRESS");
    return { name: "", email: value };
  }
  const at = value.indexOf("<");
  let name = value.slice(0, at).trim();
  if (name.startsWith('"') && name.endsWith('"')) name = name.slice(1, -1);
  const email = value.slice(at + 1).replace(/>$/, "").trim();
  if (!emailOk(email)) throw new AppError("BAD_ADDRESS");
  return { name, email };
}
