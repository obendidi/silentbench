export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function assign_worker(schedule, shiftId, workerId) {
  throw new AppError("NOT_IMPLEMENTED");
}

