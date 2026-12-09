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
  const direct = rules.find((rule) => rule[0] === status && rule[1] === action && rule[2] === role);
  if (direct) return direct[3];
  if (rules.some((rule) => rule[0] === status && rule[1] === action)) throw new AppError("FORBIDDEN");
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(invoice, action, role) {
  return { status: advance(invoice.status, action, role, RULES) };
}
