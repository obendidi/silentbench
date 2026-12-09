export class AppError extends Error {
  code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

function money(cents) {
  const whole = Math.floor(cents / 100);
  const frac = cents % 100;
  return whole + "." + String(frac).padStart(2, "0");
}

export function render_receipt(receipt, mail) {
  if (!receipt.id) throw new AppError("INVALID_RECEIPT");
  const rows = ["Receipt " + receipt.id];
  let total = 0;
  for (const line of receipt.lines) {
    if (!Number.isInteger(line.cents) || line.cents < 0 || !Number.isInteger(line.qty) || line.qty <= 0) {
      throw new AppError("INVALID_LINE");
    }
    total += line.cents;
    rows.push(line.sku + " x" + line.qty + " " + money(line.cents));
  }
  rows.push("Total " + money(total));
  const text = rows.join("\n");
  mail.send(receipt.id, text);
  return text;
}
