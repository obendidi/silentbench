export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

const RULES = [
  ["created", "pack", "warehouse", "packed"],
  ["packed", "ship", "warehouse", "shipped"],
  ["shipped", "deliver", "system", "delivered"],
  ["created", "cancel", "customer", "cancelled"],
  ["packed", "cancel", "customer", "cancelled"],
];


function advance(status, action, role, rules) {
  const direct = rules.find((rule) => rule[0] === status && rule[1] === action && rule[2] === role);
  if (direct) return direct[3];
  if (rules.some((rule) => rule[0] === status && rule[1] === action)) throw new AppError("FORBIDDEN");
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(shipment, action, role) {
  return { status: advance(shipment.status, action, role, RULES) };
}
