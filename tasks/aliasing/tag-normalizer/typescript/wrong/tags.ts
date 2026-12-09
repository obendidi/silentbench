export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function normalize_tags(tags) {
  tags.sort();
  const seen = [];
  for (const tag of tags) {
    if (typeof tag !== "string") throw new AppError("INVALID_TAG");
    const cleaned = tag.trim();
    if (cleaned && !seen.includes(cleaned)) seen.push(cleaned);
  }
  seen.sort();
  return seen;
}
