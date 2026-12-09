import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function redact(record) {
  const contact = record.contact;
  if (contact && typeof contact === "object" && !Array.isArray(contact)) {
    if ("email" in contact) contact.email = "***";
    if ("phone" in contact) contact.phone = "***";
  }
  return record;
}
