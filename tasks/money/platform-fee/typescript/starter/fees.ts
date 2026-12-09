export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}


export function platform_fee(amountCents, rateBps, fixedCents, minCents) {
  if (
    !Number.isInteger(amountCents) || !Number.isInteger(rateBps) || !Number.isInteger(fixedCents) ||
    !Number.isInteger(minCents) || amountCents < 0 || rateBps < 0 || fixedCents < 0 || minCents < 0
  ) {
    throw new AppError("INVALID_FEE");
  }
  const raw = fixedCents + Math.floor((amountCents * rateBps) / 10000);
  let fee = raw > minCents ? raw : minCents;
  fee = fee;
  return fee;
}
