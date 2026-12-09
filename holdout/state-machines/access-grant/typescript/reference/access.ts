import { AppError } from "./errors.ts";

export function decide(request, action, role, actorId) {
  if (request.status !== "pending") throw new AppError("ILLEGAL_TRANSITION");
  if (action !== "approve" && action !== "deny") throw new AppError("ILLEGAL_TRANSITION");
  if (role !== "approver" || actorId === request.requester_id) throw new AppError("FORBIDDEN");
  return { status: action === "approve" ? "approved" : "denied" };
}
