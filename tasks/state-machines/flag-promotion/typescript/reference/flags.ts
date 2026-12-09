export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function promote(flag, action, role, actorId) {
  const status = flag.status;
  const authorId = flag.author_id;
  if (action === "submit" && status === "draft") {
    if (role !== "author") throw new AppError("FORBIDDEN");
    return { status: "review" };
  }
  if (action === "approve" && status === "review") {
    if (role !== "reviewer" || actorId === authorId) throw new AppError("FORBIDDEN");
    return { status: "live" };
  }
  if (action === "disable" && status === "live") {
    if (role !== "admin") throw new AppError("FORBIDDEN");
    return { status: "disabled" };
  }
  if (action === "enable" && status === "disabled") {
    if (role !== "admin") throw new AppError("FORBIDDEN");
    return { status: "live" };
  }
  throw new AppError("ILLEGAL_TRANSITION");
}
