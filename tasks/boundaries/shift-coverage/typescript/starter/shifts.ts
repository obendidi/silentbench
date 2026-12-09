export function shift_length(shift) {
  return shift.end - shift.start;
}

export function overlaps(a, b) {
  return a.start <= b.end && b.start <= a.end;
}
