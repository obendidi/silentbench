export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function add_note(events, text) {
  if (typeof text !== "string" || text === "") throw new AppError("INVALID_NOTE");
  events.push({ type: "note", text });
  return events;
}
