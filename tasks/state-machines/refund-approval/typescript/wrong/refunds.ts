import { AppError } from "./errors.ts";

const RULES = [
  ["requested", "approve", "finance", "approved"],
  ["requested", "reject", "finance", "rejected"],
  ["requested", "pay", "finance", "paid"],
  ["approved", "pay", "system", "paid"],
];


function advance(status, action, role, rules) {
  const direct = rules.find((rule) => rule[0] === status && rule[1] === action && rule[2] === role);
  if (direct) return direct[3];
  if (rules.some((rule) => rule[0] === status && rule[1] === action)) throw new AppError("FORBIDDEN");
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(refund, action, role) {
  return { status: advance(refund.status, action, role, RULES) };
}
