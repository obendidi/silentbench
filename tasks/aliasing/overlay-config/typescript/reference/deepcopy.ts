export function deep_copy(value) {
  if (Array.isArray(value)) return value.map((item) => deep_copy(item));
  if (value && typeof value === "object") {
    const out = {};
    for (const key of Object.keys(value)) out[key] = deep_copy(value[key]);
    return out;
  }
  return value;
}
