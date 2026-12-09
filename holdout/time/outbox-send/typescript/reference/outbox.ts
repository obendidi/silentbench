export function publish(store, bus) {
  const messages = store.get("outbox") || [];
  const ordered = [...messages].sort((a, b) => a.created_at - b.created_at || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const sent = [];
  const updated = [];
  let changed = false;
  for (const message of ordered) {
    if (message.status === "sent") {
      updated.push({ ...message });
      continue;
    }
    bus.send(message.id, message.body);
    sent.push(message.id);
    updated.push({ ...message, status: "sent" });
    changed = true;
  }
  if (changed) store.set("outbox", updated);
  return { sent };
}
