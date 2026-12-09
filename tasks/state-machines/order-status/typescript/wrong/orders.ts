export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

const RULES = [
  ["draft", "place", "customer", "placed"],
  ["draft", "cancel", "customer", "cancelled"],
  ["placed", "cancel", "customer", "cancelled"],
  ["placed", "pay", "clerk", "paid"],
  ["paid", "ship", "clerk", "shipped"],
];


function advance(status, action, role, rules) {
  const found = rules.find((rule) => rule[0] === status && rule[1] === action);
  if (found) return found[3];
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(order, action, role) {
  return { status: advance(order.status, action, role, RULES) };
}
