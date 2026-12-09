export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function nameChar(ch) {
  return /[A-Za-z0-9_]/.test(ch);
}

export function mentions(text) {
  if (typeof text !== "string") throw new AppError("BAD_TEXT");
  const found = [];
  let i = 0;
  let inCode = false;
  while (i < text.length) {
    const ch = text[i];
    if (ch === "`") {
      inCode = !inCode;
      i += 1;
      continue;
    }
    if (ch === "\\" && i + 1 < text.length && text[i + 1] === "@") {
      i += 2;
      continue;
    }
    if (ch === "@" && !inCode) {
      if (i > 0 && nameChar(text[i - 1])) {
        i += 1;
        continue;
      }
      let j = i + 1;
      while (j < text.length && nameChar(text[j])) j += 1;
      if (j > i + 1) found.push(text.slice(i + 1, j));
      i = j;
      continue;
    }
    i += 1;
  }
  return found;
}
