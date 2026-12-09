import { AppError } from "./errors.ts";

const RULES = [
  ["open", "withdraw", "reporter", "closed"],
  ["open", "pend", "agent", "pending"],
  ["pending", "resume", "agent", "open"],
  ["open", "resolve", "agent", "resolved"],
  ["pending", "resolve", "agent", "resolved"],
  ["resolved", "close", "reporter", "closed"],
];


function advance(status, action, role, rules) {
  const direct = rules.find((rule) => rule[0] === status && rule[1] === action && rule[2] === role);
  if (direct) return direct[3];
  if (rules.some((rule) => rule[0] === status && rule[1] === action)) throw new AppError("FORBIDDEN");
  throw new AppError("ILLEGAL_TRANSITION");
}

export function transition(ticket, action, role) {
  return { status: advance(ticket.status, action, role, RULES) };
}
