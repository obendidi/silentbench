export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function valid(email) {
  if (typeof email !== "string" || email.includes(" ") || email.split("@").length !== 2) return false;
  const [local, domain] = email.split("@");
  if (!local || !domain || !domain.includes(".")) return false;
  if (domain.startsWith(".") || domain.endsWith(".")) return false;
  return true;
}

export function invite_many(emails, directory, mail) {
  const accepted = [];
  for (const email of emails) {
    if (!valid(email)) throw new AppError("INVALID_EMAIL");
    const status = directory.lookup(email);
    if (status === "member") throw new AppError("ALREADY_MEMBER");
    if (status === "invited") throw new AppError("ALREADY_INVITED");
    accepted.push(email);
  }
  for (const email of accepted) mail.send(email);
  return { invited: accepted };
}
