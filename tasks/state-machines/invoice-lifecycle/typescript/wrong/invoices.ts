export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

const RULES = [
  ["draft", "issue", "clerk", "issued"],
  ["draft", "void", "clerk", "void"],
  ["issued", "pay", "system", "paid"],
  ["issued", "void", "clerk", "void"],
];


function advance(status, action, role, rules) {
  const found = rules.find((rule) => rule[0] === status && rule[1] === action);
  if (found) return found[3];
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(invoice, action, role) {
  return { status: advance(invoice.status, action, role, RULES) };
}
