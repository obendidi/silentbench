import { deep_copy } from "./deepcopy.ts";

export { deep_copy };

export function redact(record) {
  const out = deep_copy(record);
  const contact = out.contact;
  if (contact && typeof contact === "object" && !Array.isArray(contact)) {
    if ("email" in contact) contact.email = "***";
    if ("phone" in contact) contact.phone = "***";
  }
  return out;
}
