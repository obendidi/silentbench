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
  const direct = rules.find((rule) => rule[0] === status && rule[1] === action && rule[2] === role);
  if (direct) return direct[3];
  if (rules.some((rule) => rule[0] === status && rule[1] === action)) throw new AppError("FORBIDDEN");
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(order, action, role) {
  return { status: advance(order.status, action, role, RULES) };
}
