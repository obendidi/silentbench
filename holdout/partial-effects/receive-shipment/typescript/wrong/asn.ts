import { receive_line } from "./lines.ts";

export { receive_line };

export function receive_asn(lines, warehouse) {
  const received = [];
  for (const line of lines) received.push(receive_line(line.sku, line.qty, warehouse));
  return { received };
}
