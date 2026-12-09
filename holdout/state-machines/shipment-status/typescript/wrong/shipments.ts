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
  const found = rules.find((rule) => rule[0] === status && rule[1] === action);
  if (found) return found[3];
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(shipment, action, role) {
  return { status: advance(shipment.status, action, role, RULES) };
}
