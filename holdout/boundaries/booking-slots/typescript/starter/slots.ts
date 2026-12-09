export function slot_length(slot) {
  return slot.end - slot.start;
}

export function overlaps(a, b) {
  return a.start <= b.end && b.start <= a.end;
}
