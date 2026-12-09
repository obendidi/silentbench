export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function overlaps(left, right) {
  return left.start < right.end && right.start < left.end;
}

export function assign_worker(schedule, shiftId, workerId) {
  const shifts = schedule.shifts;
  const target = shifts.find((shift) => shift.id === shiftId);
  if (!target) throw new AppError("UNKNOWN_SHIFT");
  for (const shift of shifts) {
    if (shift.id === shiftId || shift.worker !== workerId) continue;
    if (overlaps(shift, target)) throw new AppError("CONFLICT");
  }
  return {
    shifts: shifts.map((shift) => (shift.id === shiftId ? { ...shift, worker: workerId } : { ...shift })),
  };
}
